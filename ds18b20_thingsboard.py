#!/usr/bin/env python3
"""
Raspberry Pi 4 - DS18B20 (1-Wire Selain GPIO 4) ke ThingsBoard (Siap Jalankan di Thonny)
========================================================================================
Membaca sensor suhu keluarga DS18 (DS18B20 / DS18S20 / DS1822 / DS1825) pada
Raspberry Pi 4 menggunakan jalur 1-Wire di pin selain GPIO 4 (default: GPIO 17 /
Pin Fisik 11), lalu mengirim data suhu ke ThingsBoard (default: Server EU).

Cara Pakai di Thonny IDE (Raspberry Pi 4):
  1. Buka file `ds18b20_thingsboard.py` ini di Thonny.
  2. Ganti nilai `THINGSBOARD_TOKEN` di bawah dengan Access Token Device Anda.
  3. Klik tombol hijau Run (▶) atau tekan F5.

Prasyarat Wajib 1-Wire pada Raspberry Pi 4 (GPIO 17 - Selain GPIO 4):
  - Permanen : tambahkan `dtoverlay=w1-gpio,gpiopin=17` di
               `/boot/firmware/config.txt` (Bookworm) atau `/boot/config.txt` (Bullseye)
               lalu `sudo reboot`.
  - Sementara: `sudo dtoverlay w1-gpio gpiopin=17 && sudo modprobe w1-therm`
"""

from __future__ import annotations

import argparse
import glob
import json
import logging
import os
import random
import signal
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

# ==============================================================================
# KONFIGURASI UTAMA (UBAH LANGSUNG DI SINI LALU KLIK TOMBOL RUN ▶ DI THONNY)
# ==============================================================================
# Default menggunakan Server ThingsBoard Cloud Region Europe (EU).
#
# KETERANGAN JIKA MENGGUNAKAN SERVER THINGSBOARD YANG BERBEDA:
# 1) ThingsBoard Cloud Europe / EU (Default):
#      THINGSBOARD_HOST       = "mqtt.eu.thingsboard.cloud"   # (atau "eu.thingsboard.cloud")
#      THINGSBOARD_SERVER_URL = "https://eu.thingsboard.cloud"
#
# 2) ThingsBoard Cloud US / North America (akun di thingsboard.cloud tanpa "eu."):
#      THINGSBOARD_HOST       = "mqtt.thingsboard.cloud"      # (atau "thingsboard.cloud")
#      THINGSBOARD_SERVER_URL = "https://thingsboard.cloud"
#
# 3) ThingsBoard Live Demo (akun di demo.thingsboard.io):
#      THINGSBOARD_HOST       = "demo.thingsboard.io"
#      THINGSBOARD_SERVER_URL = "https://demo.thingsboard.io"
#      (Catatan: Jika port MQTT 1883 di server demo dibatasi, ubah THINGSBOARD_PROTOCOL = "http")
#
# 4) ThingsBoard Lokal / Self-Hosted (Docker / Server Kampus / PC Lokal):
#      THINGSBOARD_HOST       = "192.168.1.100"               # Ganti dengan IP server ThingsBoard lokal
#      THINGSBOARD_SERVER_URL = "http://192.168.1.100:8080"   # Ganti IP & port web ThingsBoard lokal
# ==============================================================================

THINGSBOARD_HOST = "mqtt.eu.thingsboard.cloud"               # Host MQTT ThingsBoard (Default: Server EU)
THINGSBOARD_SERVER_URL = "https://eu.thingsboard.cloud"      # URL Server ThingsBoard (Default: Server EU)
THINGSBOARD_TOKEN = "GANTI_DENGAN_ACCESS_TOKEN_DEVICE_ANDA"  # <-- WAJIB GANTI dengan Access Token Device Anda
THINGSBOARD_PROTOCOL = "mqtt"                                # Pilihan protokol: "mqtt" (default) atau "http"
THINGSBOARD_MQTT_PORT = 1883                                 # Port MQTT: 1883 (standar) atau 8883 (jika TLS=True)
THINGSBOARD_USE_TLS = False                                  # Ubah ke True jika memakai MQTTS port 8883
THINGSBOARD_MQTT_TOPIC = "v1/devices/me/telemetry"           # Topic MQTT telemetri standar ThingsBoard
THINGSBOARD_HTTP_TIMEOUT = 10                                # Batas waktu tunggu HTTP/HTTPS (detik)

# Konfigurasi Sensor Suhu DS18B20 (1-Wire pada Pin Selain GPIO 4)
W1_GPIO_PIN = 17                                             # Nomor BCM GPIO selain 4 (17 = Pin Fisik 11)
DS18_SENSOR_ID = ""                                          # Kosongkan ("") agar ID sensor 28-xxxx terdeteksi otomatis
READ_INTERVAL = 5.0                                          # Jeda pembacaan & pengiriman suhu (detik)

# Mode Belajar / Uji Coba di Thonny (ubah ke True jika ingin mengetes bertahap)
SIMULATE_MODE = False                                        # True = kirim suhu simulasi tanpa perlu sensor fisik
DRY_RUN_MODE = False                                         # True = tes baca sensor di Shell Thonny tanpa kirim ke ThingsBoard
# ==============================================================================

W1_BASE_DIR = "/sys/bus/w1/devices"
# Prefix family code Dallas 1-Wire untuk keluarga sensor suhu DS18:
# 28 = DS18B20, 10 = DS18S20 / DS1820, 22 = DS1822, 3b = DS1825, 42 = DS28EA00
DS18_FAMILY_PREFIXES = ("28-", "10-", "22-", "3b-", "42-")
PLACEHOLDER_TOKEN = "GANTI_DENGAN_ACCESS_TOKEN_DEVICE_ANDA"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("ds18b20_thingsboard")

_RUNNING = True


def _handle_signal(signum: int, _frame: Any) -> None:
    global _RUNNING
    logger.info("Menerima sinyal berhenti (%s). Menutup koneksi dengan aman...", signum)
    _RUNNING = False


@dataclass
class AppConfig:
    server_url: str
    host: str
    port: int
    token: str
    protocol: str  # "mqtt" | "http"
    use_tls: bool
    gpio_pin: int
    sensor_id: Optional[str]
    interval: float
    simulate: bool
    dry_run: bool
    once: bool


class DS18SensorError(RuntimeError):
    """Exception ketika sensor DS18x20 tidak ditemukan atau gagal dibaca."""


def discover_ds18_sensors(base_dir: str = W1_BASE_DIR) -> list[str]:
    """Mencari seluruh ID sensor keluarga DS18 yang terdaftar di bus 1-Wire Linux."""
    if not os.path.isdir(base_dir):
        return []

    sensors: list[str] = []
    for prefix in DS18_FAMILY_PREFIXES:
        pattern = os.path.join(base_dir, f"{prefix}*")
        for full_path in sorted(glob.glob(pattern)):
            if os.path.isdir(full_path):
                sensors.append(os.path.basename(full_path))
    return sensors


def parse_w1_slave_content(content: str) -> float:
    """
    Mem-parsing isi file `/sys/bus/w1/devices/<sensor_id>/w1_slave`.

    Contoh format standar kernel Linux:
        73 01 4b 46 7f ff 0d 10 41 : crc=41 YES
        73 01 4b 46 7f ff 0d 10 41 t=23187
    """
    lines = [line.strip() for line in content.strip().splitlines() if line.strip()]
    if len(lines) < 2:
        raise DS18SensorError(f"Format data w1_slave tidak lengkap: {content!r}")

    if not lines[0].endswith("YES"):
        raise DS18SensorError(f"Validasi CRC 1-Wire gagal (cek kabel/resistor 4.7k): {lines[0]}")

    marker_pos = lines[1].find("t=")
    if marker_pos == -1:
        raise DS18SensorError(f"Nilai suhu 't=' tidak ditemukan pada w1_slave: {lines[1]}")

    raw_milli_c = int(lines[1][marker_pos + 2 :])
    if raw_milli_c == 85000:
        raise DS18SensorError(
            "Sensor mengembalikan nilai reset awal 85.0°C (konversi belum selesai / power drop)."
        )
    if raw_milli_c <= -127000:
        raise DS18SensorError("Sensor terputus atau jalur DATA bermasalah (-127°C).")

    return round(raw_milli_c / 1000.0, 3)


def read_ds18_temperature_c(
    sensor_id: Optional[str] = None,
    gpio_pin: int = 17,
    base_dir: str = W1_BASE_DIR,
    retries: int = 3,
) -> tuple[str, float]:
    """
    Membaca suhu (°C) dari sensor DS18B20 melalui sysfs kernel 1-Wire.
    Mengembalikan tuple `(sensor_id, temperature_celsius)`.
    """
    if not os.path.isdir(base_dir):
        raise DS18SensorError(
            f"Direktori 1-Wire '{base_dir}' tidak ditemukan.\n"
            f"Pastikan 1-Wire sudah diaktifkan pada GPIO {gpio_pin} (selain GPIO 4):\n"
            f"  1) Sementara (tanpa reboot): sudo dtoverlay w1-gpio gpiopin={gpio_pin} && sudo modprobe w1-therm\n"
            f"  2) Permanen (di config.txt): dtoverlay=w1-gpio,gpiopin={gpio_pin}"
        )

    target_id = sensor_id
    if not target_id:
        detected = discover_ds18_sensors(base_dir=base_dir)
        if not detected:
            raise DS18SensorError(
                f"Tidak ada sensor DS18x20 di '{base_dir}'.\n"
                f"Cek hal berikut:\n"
                f"  - Wiring VCC ke 3.3V (Pin 1), GND ke GND (Pin 6/9), DATA ke GPIO {gpio_pin}\n"
                f"  - Resistor pull-up 4.7 kOhm terpasang antara 3.3V dan jalur DATA\n"
                f"  - Overlay aktif di GPIO {gpio_pin}: dtoverlay=w1-gpio,gpiopin={gpio_pin}"
            )
        target_id = detected[0]

    slave_file = Path(base_dir) / target_id / "w1_slave"
    if not slave_file.is_file():
        raise DS18SensorError(f"File sensor '{slave_file}' tidak ditemukan.")

    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        try:
            raw_text = slave_file.read_text(encoding="utf-8")
            temp_c = parse_w1_slave_content(raw_text)
            return target_id, temp_c
        except (OSError, ValueError, DS18SensorError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.35)

    raise DS18SensorError(f"Gagal membaca sensor {target_id} setelah {retries} percobaan: {last_err}")


class ThingsBoardPublisher:
    """Pengirim telemetri ke ThingsBoard menggunakan MQTT atau HTTP REST API."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._mqtt_client: Any = None
        self._connected = False

    def connect(self) -> None:
        if self.config.dry_run:
            logger.info("Mode --dry-run aktif: data hanya ditampilkan di terminal.")
            return

        if not self.config.token or self.config.token == PLACEHOLDER_TOKEN:
            raise ValueError(
                "THINGSBOARD_TOKEN belum diisi! Ganti nilai THINGSBOARD_TOKEN di bagian paling atas "
                "kode ds18b20_thingsboard.py dengan Access Token Device ThingsBoard Anda "
                "(atau ubah DRY_RUN_MODE = True untuk uji baca sensor saja di Thonny)."
            )

        if self.config.protocol == "mqtt":
            self._connect_mqtt()
        elif self.config.protocol == "http":
            logger.info(
                "Menggunakan protokol HTTP/HTTPS ke %s/api/v1/<TOKEN>/telemetry",
                self._build_http_base_url(),
            )
        else:
            raise ValueError(f"Protokol tidak didukung: {self.config.protocol}")

    def _connect_mqtt(self) -> None:
        try:
            import paho.mqtt.client as mqtt  # type: ignore[import-not-found]
        except ImportError as exc:
            raise RuntimeError(
                "Paket 'paho-mqtt' belum terinstal. Di Thonny: klik menu Tools -> Manage packages -> "
                "cari 'paho-mqtt' -> Install (atau di terminal: sudo apt install -y python3-paho-mqtt), "
                "atau ubah THINGSBOARD_PROTOCOL = 'http'."
            ) from exc

        # Kompatibel penuh dengan paho-mqtt v2.x maupun v1.x
        if hasattr(mqtt, "CallbackAPIVersion"):
            client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=f"rpi4-ds18-gpio{self.config.gpio_pin}",
            )

            def on_connect(
                _client: Any,
                _userdata: Any,
                _flags: Any,
                reason_code: Any,
                _properties: Any = None,
            ) -> None:
                rc_val = getattr(reason_code, "value", reason_code)
                if rc_val == 0:
                    self._connected = True
                    logger.info(
                        "Terhubung ke ThingsBoard MQTT (%s:%d)",
                        self.config.host,
                        self.config.port,
                    )
                else:
                    self._connected = False
                    logger.error(
                        "Gagal autentikasi/koneksi MQTT ThingsBoard (reason_code=%s). Cek Access Token!",
                        reason_code,
                    )

            def on_disconnect(
                _client: Any,
                _userdata: Any,
                _disconnect_flags: Any = None,
                reason_code: Any = None,
                _properties: Any = None,
            ) -> None:
                self._connected = False
                if _RUNNING:
                    logger.warning("Koneksi MQTT terputus (reason=%s), mencoba reconnect...", reason_code)

        else:
            client = mqtt.Client(client_id=f"rpi4-ds18-gpio{self.config.gpio_pin}")

            def on_connect(_client: Any, _userdata: Any, _flags: Any, rc: int) -> None:
                if rc == 0:
                    self._connected = True
                    logger.info(
                        "Terhubung ke ThingsBoard MQTT (%s:%d)",
                        self.config.host,
                        self.config.port,
                    )
                else:
                    self._connected = False
                    logger.error("Gagal koneksi MQTT ThingsBoard (rc=%s). Cek Access Token!", rc)

            def on_disconnect(_client: Any, _userdata: Any, rc: int) -> None:
                self._connected = False
                if _RUNNING and rc != 0:
                    logger.warning("Koneksi MQTT terputus tiba-tiba (rc=%s), mencoba reconnect...", rc)

        # ThingsBoard menggunakan Access Token sebagai username MQTT (password kosong)
        client.username_pw_set(self.config.token)
        if self.config.use_tls:
            client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)

        client.on_connect = on_connect
        client.on_disconnect = on_disconnect
        client.reconnect_delay_set(min_delay=1, max_delay=30)

        client.connect(self.config.host, self.config.port, keepalive=60)
        client.loop_start()
        self._mqtt_client = client

        # Tunggu maksimal 5 detik untuk konfirmasi handshake awal
        deadline = time.monotonic() + 5.0
        while not self._connected and time.monotonic() < deadline:
            time.sleep(0.1)

    def publish(self, payload: dict[str, Any]) -> None:
        json_body = json.dumps(payload)
        if self.config.dry_run:
            logger.info("[DRY-RUN] Telemetry JSON: %s", json_body)
            return

        if self.config.protocol == "mqtt":
            if self._mqtt_client is None:
                raise RuntimeError("MQTT client belum diinisialisasi.")
            info = self._mqtt_client.publish(THINGSBOARD_MQTT_TOPIC, json_body, qos=1)
            info.wait_for_publish(timeout=5.0)
            if info.rc != 0:
                raise RuntimeError(f"Gagal publish MQTT ke ThingsBoard (rc={info.rc})")
        else:
            self._publish_http(json_body)

    def _build_http_base_url(self) -> str:
        scheme = "https" if self.config.use_tls else "http"
        default_port = 443 if self.config.use_tls else 80
        port_part = "" if self.config.port == default_port else f":{self.config.port}"
        return f"{scheme}://{self.config.host}{port_part}"

    def _publish_http(self, json_body: str) -> None:
        url = f"{self._build_http_base_url()}/api/v1/{self.config.token}/telemetry"

        req = urllib.request.Request(
            url=url,
            data=json_body.encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=THINGSBOARD_HTTP_TIMEOUT) as resp:
                if resp.status not in (200, 201, 204):
                    raise RuntimeError(f"ThingsBoard HTTP mengembalikan status {resp.status}")
        except urllib.error.HTTPError as exc:
            raise RuntimeError(
                f"HTTP Error {exc.code} saat kirim ke ThingsBoard ({exc.reason}). Cek Access Token & Server URL!"
            ) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Gagal menghubungi server ThingsBoard ({url}): {exc.reason}") from exc

    def close(self) -> None:
        if self._mqtt_client is not None:
            try:
                self._mqtt_client.loop_stop()
                self._mqtt_client.disconnect()
            except Exception as exc:  # noqa: BLE001
                logger.debug("Gagal menutup koneksi MQTT: %s", exc)


def _extract_hostname(url_or_host: str) -> str:
    """Mengekstrak hostname murni dari URL (misal https://eu.thingsboard.cloud -> eu.thingsboard.cloud)."""
    cleaned = url_or_host.strip()
    if "://" in cleaned:
        parsed = urllib.parse.urlsplit(cleaned)
        return parsed.hostname or cleaned
    return cleaned.split("/")[0].split(":")[0]


def build_config(argv: Optional[list[str]] = None) -> AppConfig:
    parser = argparse.ArgumentParser(
        description="Pembaca Sensor Suhu DS18B20 Raspberry Pi 4 (Non-GPIO 4) ke ThingsBoard"
    )
    parser.add_argument(
        "--server-url",
        default=THINGSBOARD_SERVER_URL,
        help=f"Server URL ThingsBoard untuk HTTP/HTTPS (default: {THINGSBOARD_SERVER_URL})",
    )
    parser.add_argument(
        "--host",
        default=None,
        help=f"Hostname/IP ThingsBoard (default MQTT: {THINGSBOARD_HOST})",
    )
    parser.add_argument(
        "--protocol",
        choices=("mqtt", "http"),
        default=THINGSBOARD_PROTOCOL.strip().lower(),
        help=f"Protokol pengiriman telemetri: mqtt atau http (default: {THINGSBOARD_PROTOCOL})",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help="Port ThingsBoard (otomatis: 1883 MQTT, 8883 MQTTS, 443 HTTPS, 8080 HTTP lokal)",
    )
    parser.add_argument(
        "--tls",
        action="store_true",
        default=THINGSBOARD_USE_TLS,
        help="Aktifkan TLS/SSL (MQTTS port 8883 atau HTTPS port 443)",
    )
    parser.add_argument(
        "--token",
        default=THINGSBOARD_TOKEN,
        help="Access Token Device ThingsBoard",
    )
    parser.add_argument(
        "--gpio-pin",
        type=int,
        default=W1_GPIO_PIN,
        help=f"Nomor BCM GPIO jalur DATA 1-Wire selain GPIO 4 (default: {W1_GPIO_PIN} / Pin Fisik 11)",
    )
    parser.add_argument(
        "--sensor-id",
        default=DS18_SENSOR_ID.strip() or None,
        help="ID sensor spesifik (contoh: 28-01204f8a9b1c). Kosongkan untuk auto-detect.",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=float(READ_INTERVAL),
        help=f"Interval pembacaan suhu dalam detik (default: {READ_INTERVAL})",
    )
    parser.add_argument(
        "--simulate",
        action="store_true",
        default=SIMULATE_MODE,
        help="Simulasikan pembacaan suhu DS18B20 tanpa sensor fisik",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=DRY_RUN_MODE,
        help="Baca sensor dan tampilkan di Shell/terminal tanpa mengirim ke ThingsBoard",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Baca & kirim satu kali saja lalu keluar",
    )

    args = parser.parse_args(argv)

    if args.gpio_pin == 4:
        logger.warning(
            "PERINGATAN: Anda memilih GPIO 4, padahal konfigurasi proyek ini ditujukan untuk "
            "pin SELAIN GPIO 4 (contoh: W1_GPIO_PIN = 17)."
        )

    if args.protocol == "mqtt":
        raw_mqtt_target = args.host or THINGSBOARD_HOST or args.server_url
        resolved_host = _extract_hostname(raw_mqtt_target)
        use_tls = args.tls
        if args.port is not None:
            resolved_port = args.port
        elif use_tls and THINGSBOARD_MQTT_PORT == 1883:
            resolved_port = 8883
        else:
            resolved_port = THINGSBOARD_MQTT_PORT
    else:
        # Protokol HTTP / HTTPS: ambil skema, host, dan port otomatis dari THINGSBOARD_SERVER_URL
        target_url = args.host if (args.host and "://" in args.host) else args.server_url
        parsed_url = (
            urllib.parse.urlsplit(target_url)
            if "://" in target_url
            else urllib.parse.urlsplit(f"{'https' if args.tls else 'http'}://{target_url}")
        )
        url_is_https = parsed_url.scheme.lower() == "https"
        if args.host and "://" not in args.host:
            resolved_host = _extract_hostname(args.host)
            use_tls = args.tls
            default_http_port = 443 if use_tls else 8080
        else:
            resolved_host = parsed_url.hostname or _extract_hostname(target_url)
            use_tls = args.tls or url_is_https
            default_http_port = parsed_url.port or (443 if use_tls else 80)

        resolved_port = args.port if args.port is not None else default_http_port

    return AppConfig(
        server_url=args.server_url,
        host=resolved_host,
        port=resolved_port,
        token=args.token.strip(),
        protocol=args.protocol,
        use_tls=use_tls,
        gpio_pin=args.gpio_pin,
        sensor_id=args.sensor_id,
        interval=max(1.0, args.interval),
        simulate=args.simulate,
        dry_run=args.dry_run,
        once=args.once,
    )


def main(argv: Optional[list[str]] = None) -> int:
    global _RUNNING
    _RUNNING = True

    signal.signal(signal.SIGINT, _handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _handle_signal)

    try:
        config = build_config(argv)
    except Exception as exc:  # noqa: BLE001
        logger.error("Konfigurasi tidak valid: %s", exc)
        return 2

    logger.info(
        "Memulai pembaca DS18x20 | GPIO BCM=%d (Non-GPIO 4) | Protokol=%s | Interval=%.1fs",
        config.gpio_pin,
        "DRY-RUN" if config.dry_run else config.protocol.upper(),
        config.interval,
    )

    if not config.simulate:
        sensors = discover_ds18_sensors()
        if sensors:
            logger.info("Sensor DS18x20 terdeteksi di bus 1-Wire: %s", ", ".join(sensors))

    publisher = ThingsBoardPublisher(config)
    try:
        publisher.connect()
    except KeyboardInterrupt:
        logger.info("Dihentikan oleh pengguna (Stop / Ctrl+C).")
        return 0
    except Exception as exc:  # noqa: BLE001
        logger.error("Gagal menginisialisasi koneksi ThingsBoard: %s", exc)
        return 1

    sim_temp = 27.5
    exit_code = 0

    try:
        while _RUNNING:
            cycle_start = time.monotonic()
            try:
                if config.simulate:
                    sim_temp = round(max(18.0, min(42.0, sim_temp + random.uniform(-0.35, 0.35))), 2)
                    sensor_id = config.sensor_id or "28-sim000017b20"
                    temp_c = sim_temp
                else:
                    sensor_id, temp_c = read_ds18_temperature_c(
                        sensor_id=config.sensor_id,
                        gpio_pin=config.gpio_pin,
                    )

                temp_f = round((temp_c * 9.0 / 5.0) + 32.0, 2)
                telemetry = {
                    "temperature_c": round(temp_c, 2),
                    "temperature_f": temp_f,
                    "sensor_id": sensor_id,
                    "gpio_pin": config.gpio_pin,
                }

                publisher.publish(telemetry)
                logger.info(
                    "Sensor=%s | GPIO=%d | Suhu=%.2f °C (%.2f °F) -> %s",
                    sensor_id,
                    config.gpio_pin,
                    temp_c,
                    temp_f,
                    "Shell Thonny (Dry-Run)" if config.dry_run else f"ThingsBoard ({config.host})",
                )
            except DS18SensorError as exc:
                logger.error("Kesalahan baca sensor DS18x20:\n%s", exc)
                if config.once:
                    exit_code = 1
                    break
            except Exception as exc:  # noqa: BLE001
                logger.error("Gagal mengirim telemetri: %s", exc)
                if config.once:
                    exit_code = 1
                    break

            if config.once:
                break

            elapsed = time.monotonic() - cycle_start
            sleep_remaining = max(0.0, config.interval - elapsed)
            end_sleep = time.monotonic() + sleep_remaining
            while _RUNNING and time.monotonic() < end_sleep:
                time.sleep(min(0.25, end_sleep - time.monotonic()))
    except KeyboardInterrupt:
        logger.info("Dihentikan oleh pengguna (Stop / Ctrl+C).")
    finally:
        publisher.close()
        logger.info("Program selesai.")

    return exit_code


if __name__ == "__main__":
    status = main()
    if status != 0:
        sys.exit(status)
