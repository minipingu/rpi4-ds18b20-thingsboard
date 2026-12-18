#!/usr/bin/env python3
"""
Kode Raspi Connect(2) : rpuak_34BPR7z6MEVyqmP3CE2RN5JR
Raspberry Pi 4 - DS18B20 Multi-Port 1-Wire (Tinggal Colok) ke ThingsBoard (Thonny Ready)
========================================================================================
Membaca satu atau banyak sensor suhu keluarga DS18 (DS18B20 / DS18S20 / DS1822 / DS1825)
pada Raspberry Pi 4 di SEMUA 17 port GPIO bebas (termasuk GPIO 4 — mode plug-and-play /
tinggal colok ke port mana saja yang sudah diaktifkan), lalu mengirim data ke ThingsBoard.

Cara Pakai di Thonny IDE (Raspberry Pi 4) — Tanpa Wajib Edit config.txt Manual:
  1. Buka file `ds18b20_thingsboard.py` ini di Thonny.
  2. Ganti nilai `THINGSBOARD_TOKEN` di bawah dengan Access Token Device Anda.
  3. Isi `SUDO_PASSWORD` di bawah dengan password Raspberry Pi Anda jika `sudo` meminta password.
  4. (Opsional) Sesuaikan daftar pin di `W1_GPIO_PINS` jika ada pin yang dipakai perangkat lain.
  5. Klik tombol hijau Run (▶) atau tekan F5 — program otomatis mengaktifkan `dtoverlay w1-gpio`,
     modul `w1-therm`, internal pull-up port kosong, serta menginstal `paho-mqtt` bila belum ada!

Opsional Jika Ingin Aktif Permanen Sejak Boot Awal (`/boot/firmware/config.txt`):
  dtoverlay=w1-gpio,gpiopin=4
  dtoverlay=w1-gpio,gpiopin=5
  dtoverlay=w1-gpio,gpiopin=6
  dtoverlay=w1-gpio,gpiopin=12
  dtoverlay=w1-gpio,gpiopin=13
  dtoverlay=w1-gpio,gpiopin=16
  dtoverlay=w1-gpio,gpiopin=17
  dtoverlay=w1-gpio,gpiopin=18
  dtoverlay=w1-gpio,gpiopin=19
  dtoverlay=w1-gpio,gpiopin=20
  dtoverlay=w1-gpio,gpiopin=21
  dtoverlay=w1-gpio,gpiopin=22
  dtoverlay=w1-gpio,gpiopin=23
  dtoverlay=w1-gpio,gpiopin=24
  dtoverlay=w1-gpio,gpiopin=25
  dtoverlay=w1-gpio,gpiopin=26
  dtoverlay=w1-gpio,gpiopin=27
"""

from __future__ import annotations

import argparse
import glob
import importlib
import json
import logging
import os
import shutil
import signal
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence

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
THINGSBOARD_TOKEN = "thingsboard_token_123"  # <-- WAJIB GANTI dengan Access Token Device Anda
SUDO_PASSWORD = "12345678" # <-- Isi password login Raspberry Pi jika sudo butuh password
THINGSBOARD_PROTOCOL = "mqtt"                                # Pilihan protokol: "mqtt" (default) atau "http"
THINGSBOARD_MQTT_PORT = 1883                                 # Port MQTT: 1883 (standar) atau 8883 (jika TLS=True)
THINGSBOARD_USE_TLS = False                                  # Ubah ke True jika memakai MQTTS port 8883
THINGSBOARD_MQTT_TOPIC = "v1/devices/me/telemetry"           # Topic MQTT telemetri standar ThingsBoard
THINGSBOARD_HTTP_TIMEOUT = 10
                                # Batas waktu tunggu HTTP/HTTPS (detik)
# [WARNING WAJIB]: HARUS AKTIFKAN 1-WIRE DI MENU INTERFACES RASPBERRY PI OS TERLEBIH DAHULU!
# (Menu Raspberry Pi -> Preferences -> Raspberry Pi Configuration / Control Centre -> Tab Interfaces -> 1-Wire: ON -> OK -> Reboot)

# Daftar 17 port BCM GPIO Raspberry Pi 4 yang 100% bebas fungsi khusus default
# (bebas dari I2C GPIO 2-3, UART GPIO 14-15, SPI0 GPIO 7-11, & HAT EEPROM GPIO 0-1):
AVAILABLE_W1_GPIO_PINS = (4, 5, 6, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27)
# Opsional 5 pin SPI0 (bisa ditambahkan ke W1_GPIO_PINS jika bus SPI0 tidak dipakai):
OPTIONAL_SPI_W1_GPIO_PINS = (7, 8, 9, 10, 11)

# Konfigurasi Sensor Suhu DS18B20 (Mode Multi-Port Tinggal Colok & Auto-Overlay)
# Saat klik Run (▶), semua pin di W1_GPIO_PINS yang belum aktif otomatis dinyalakan via dtoverlay & w1-therm:
W1_GPIO_PINS = [4, 5, 6, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27]
W1_GPIO_PIN = 0                                              # 0 = Auto-scan SEMUA port 1-Wire aktif (isi mis. 17 jika ingin kunci 1 port saja)
DS18_SENSOR_ID = ""                                          # Kosongkan ("") agar semua sensor 28-xxxx di port mana pun terdeteksi otomatis
READ_INTERVAL = 5.0                                          # Jeda pembacaan & pengiriman suhu (detik)
AUTO_ENABLE_W1_OVERLAY = True                                # True = otomatis jalankan dtoverlay w1-gpio & modprobe w1-therm saat klik Run
AUTO_PULL_UP_IDLE_PORTS = True                               # Aktifkan internal pull-up (~50k) di port kosong agar bebas ghost device 00-xxxx
FAST_HOTPLUG_SCAN = True                                     # True = pangkas jeda pindah port dari 10-100 detik menjadi ~1 detik (instan)
FAST_HOTPLUG_POLL_INTERVAL = 0.4                             # Jeda cek ulang cepat (detik) saat kabel sensor sedang dicabut/dipindah port
AUTO_INSTALL_PAHO_MQTT = True                                # True = auto-install paho-mqtt ke ./.vendor jika belum ada (aman PEP 668, tanpa sudo)
AUTO_FALLBACK_HTTP = True                                    # True = otomatis beralih ke HTTP/HTTPS jika auto-install paho-mqtt gagal
# ==============================================================================

W1_BASE_DIR = "/sys/bus/w1/devices"
W1_PLATFORM_DRIVER_DIR = "/sys/bus/platform/drivers/w1-gpio"
# Prefix family code Dallas 1-Wire untuk keluarga sensor suhu DS18:
# 28 = DS18B20, 10 = DS18S20 / DS1820, 22 = DS1822, 3b = DS1825, 42 = DS28EA00
DS18_FAMILY_PREFIXES = ("28-", "10-", "22-", "3b-", "42-")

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


@dataclass(frozen=True)
class W1MasterBus:
    master_name: str
    gpio_pin: Optional[int]
    sensor_ids: tuple[str, ...]


@dataclass(frozen=True)
class SensorReading:
    sensor_id: str
    temperature_c: float
    gpio_pin: Optional[int]


@dataclass
class AppConfig:
    server_url: str
    host: str
    port: int
    token: str
    protocol: str  # "mqtt" | "http"
    use_tls: bool
    gpio_pin: int  # 0 = auto-scan semua port aktif, >0 = filter port BCM tertentu
    sensor_id: Optional[str]
    interval: float
    once: bool
    gpio_pins: tuple[int, ...] = AVAILABLE_W1_GPIO_PINS
    auto_overlay: bool = True
    auto_pullup: bool = True
    fast_hotplug: bool = True
    hotplug_poll_interval: float = 0.4
    auto_install_mqtt: bool = True
    auto_fallback_http: bool = True
    sudo_password: str = ""
    explicit_host: Optional[str] = None


class DS18SensorError(RuntimeError):
    """Exception ketika sensor DS18x20 tidak ditemukan atau gagal dibaca."""


class DS18DisconnectedError(DS18SensorError):
    """Exception ketika sensor baru saja dicabut/dipindah dari port lama (w1_slave kosong)."""

    def __init__(self, sensor_id: str, message: str) -> None:
        super().__init__(message)
        self.sensor_id = sensor_id


class DS18NoSensorFoundError(DS18SensorError):
    """Exception ketika belum ada satu pun sensor DS18x20 yang tercolok di bus 1-Wire."""


def _master_sort_key(master_path: str) -> tuple[int, str]:
    name = os.path.basename(master_path)
    suffix = name.removeprefix("w1_bus_master")
    return (int(suffix), name) if suffix.isdigit() else (9999, name)


def _extract_gpio_pin_from_dt_node(node_dir: Path) -> Optional[int]:
    """Mengekstrak nomor BCM GPIO dari sebuah node Device Tree `onewire@...`."""
    try:
        resolved = node_dir.resolve()
    except OSError:
        resolved = node_dir

    gpios_candidates = (
        node_dir / "of_node" / "gpios",
        resolved / "of_node" / "gpios",
        resolved.parent / "of_node" / "gpios",
        node_dir / "device" / "of_node" / "gpios",
    )
    for gpios_file in gpios_candidates:
        try:
            if gpios_file.is_file():
                raw = gpios_file.read_bytes()
                if len(raw) >= 8:
                    return int.from_bytes(raw[4:8], byteorder="big")
        except OSError:
            continue

    for candidate_path in (node_dir, resolved, resolved.parent):
        node_name = candidate_path.name
        if node_name.startswith("onewire@"):
            unit_hex = node_name.split("@", 1)[1]
            if unit_hex == "0":
                return 4
            try:
                return int(unit_hex, 16)
            except ValueError:
                return None
        elif node_name == "onewire":
            return 4

    return None


def _resolve_master_gpio_pin(master_dir: Path) -> Optional[int]:
    """Mendeteksi nomor BCM GPIO langsung dari direktori `w1_bus_masterX` bila tersedia."""
    return _extract_gpio_pin_from_dt_node(master_dir)


def discover_platform_w1_pins(platform_driver_dir: str = W1_PLATFORM_DRIVER_DIR) -> list[int]:
    """
    Mendeteksi seluruh nomor BCM GPIO `w1-gpio` yang sudah aktif di kernel melalui
    `/sys/bus/platform/drivers/w1-gpio/onewire*`, diurutkan berdasarkan urutan binding
    driver (`lstat().st_ino` di kernfs) agar selaras dengan urutan `w1_bus_master1..N`.
    """
    if not os.path.isdir(platform_driver_dir):
        return []

    entries_with_ino: list[tuple[int, str, int]] = []
    try:
        names = os.listdir(platform_driver_dir)
    except OSError:
        return []

    for name in names:
        if not name.startswith("onewire"):
            continue
        entry_path = Path(platform_driver_dir) / name
        pin = _extract_gpio_pin_from_dt_node(entry_path)
        if pin is None:
            continue
        try:
            ino = entry_path.lstat().st_ino
        except OSError:
            ino = 0
        entries_with_ino.append((ino, name, pin))

    entries_with_ino.sort(key=lambda item: (item[0], item[1]))
    ordered_pins: list[int] = []
    for _ino, _name, pin in entries_with_ino:
        if pin not in ordered_pins:
            ordered_pins.append(pin)
    return ordered_pins


def discover_w1_masters(
    base_dir: str = W1_BASE_DIR,
    platform_driver_dir: str = W1_PLATFORM_DRIVER_DIR,
) -> list[W1MasterBus]:
    """Memindai seluruh bus master 1-Wire aktif (`w1_bus_master*`) beserta pin GPIO & sensornya."""
    if not os.path.isdir(base_dir):
        return []

    platform_pins = discover_platform_w1_pins(platform_driver_dir=platform_driver_dir)
    masters: list[W1MasterBus] = []
    pattern = os.path.join(base_dir, "w1_bus_master*")
    master_paths = sorted(glob.glob(pattern), key=_master_sort_key)

    for idx, full_path in enumerate(master_paths):
        master_dir = Path(full_path)
        if not master_dir.is_dir():
            continue

        gpio_pin = _resolve_master_gpio_pin(master_dir)
        if gpio_pin is None and idx < len(platform_pins):
            gpio_pin = platform_pins[idx]

        slaves_file = master_dir / "w1_master_slaves"
        sensor_ids: list[str] = []
        if slaves_file.is_file():
            try:
                raw_slaves = slaves_file.read_text(encoding="utf-8")
                for line in raw_slaves.splitlines():
                    candidate = line.strip()
                    if candidate.startswith(DS18_FAMILY_PREFIXES) and (Path(base_dir) / candidate).is_dir():
                        sensor_ids.append(candidate)
            except OSError:
                pass

        masters.append(
            W1MasterBus(
                master_name=master_dir.name,
                gpio_pin=gpio_pin,
                sensor_ids=tuple(sorted(sensor_ids)),
            )
        )
    return masters


def _find_system_binary(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for directory in ("/usr/bin", "/usr/sbin", "/sbin", "/bin"):
        candidate = os.path.join(directory, name)
        if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def _can_run_privileged() -> bool:
    if getattr(os, "geteuid", lambda: -1)() == 0:
        return True
    return _find_system_binary("sudo") is not None


def _run_privileged_cmd(
    binary_path: str,
    args: Sequence[str],
    sudo_password: str = "",
    timeout: float = 10.0,
    extra_env: Optional[dict[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    """
    Menjalankan perintah berhak akses root:
      - Jika sudah root: langsung eksekusi binary.
      - Jika `sudo_password` diisi: gunakan `sudo -S -p ""` lewat stdin (tanpa membocorkan password ke log).
      - Jika `sudo_password` kosong: gunakan `sudo -n` (non-interaktif agar tidak hang di Thonny).
    """
    env = {**os.environ, **(extra_env or {})}
    if getattr(os, "geteuid", lambda: -1)() == 0:
        return subprocess.run(
            [binary_path, *args],
            check=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
        )

    sudo_path = _find_system_binary("sudo")
    if sudo_path is None:
        return subprocess.CompletedProcess(
            [binary_path, *args],
            returncode=127,
            stdout="",
            stderr="perintah 'sudo' tidak ditemukan di sistem",
        )

    if sudo_password:
        return subprocess.run(
            [sudo_path, "-S", "-p", "", binary_path, *args],
            input=f"{sudo_password}\n",
            check=False,
            capture_output=True,
            text=True,
            env=env,
            timeout=timeout,
        )

    return subprocess.run(
        [sudo_path, "-n", binary_path, *args],
        check=False,
        capture_output=True,
        text=True,
        env=env,
        timeout=timeout,
    )


def ensure_w1_kernel_overlays(
    target_pins: tuple[int, ...],
    sudo_password: str = "",
    base_dir: str = W1_BASE_DIR,
    therm_module_dir: str = "/sys/module/w1_therm",
    platform_driver_dir: str = W1_PLATFORM_DRIVER_DIR,
) -> list[int]:
    """
    Mengaktifkan `dtoverlay w1-gpio gpiopin=<pin>` dan modul `w1-therm` secara otomatis di runtime
    untuk seluruh pin di `target_pins` yang belum aktif di kernel Linux (tanpa perlu edit config.txt
    atau reboot). Pin yang sudah aktif dari `config.txt` otomatis dilewati.
    """
    if not target_pins or not sys.platform.startswith("linux"):
        return []

    masters = discover_w1_masters(base_dir=base_dir, platform_driver_dir=platform_driver_dir)
    platform_pins = set(discover_platform_w1_pins(platform_driver_dir=platform_driver_dir))
    already_active = {m.gpio_pin for m in masters if m.gpio_pin is not None} | platform_pins

    missing_pins: list[int] = []
    seen_pins: set[int] = set()
    for pin in target_pins:
        if pin in seen_pins:
            continue
        seen_pins.add(pin)
        if pin < 2 or pin > 27:
            logger.warning("Mengabaikan GPIO %d di W1_GPIO_PINS (hanya BCM 2..27 yang valid untuk 1-Wire).", pin)
            continue
        if pin not in already_active:
            missing_pins.append(pin)

    therm_loaded = os.path.isdir(therm_module_dir)
    if not missing_pins and therm_loaded:
        return []

    newly_activated: list[int] = []
    auth_failed = False
    if missing_pins:
        dtoverlay_bin = _find_system_binary("dtoverlay")
        if dtoverlay_bin is None:
            logger.warning(
                "Perintah 'dtoverlay' tidak ditemukan; lewati auto-aktivasi port %s.",
                missing_pins,
            )
        elif not _can_run_privileged():
            logger.warning(
                "Tidak memiliki akses root/sudo untuk menjalankan 'dtoverlay' pada port %s.",
                missing_pins,
            )
        else:
            logger.info(
                "Mengaktifkan otomatis dtoverlay w1-gpio untuk %d port yang belum aktif: %s",
                len(missing_pins),
                ", ".join(f"GPIO {p}" for p in missing_pins),
            )
            failed_pins: list[int] = []
            last_error = ""
            for idx, pin in enumerate(missing_pins):
                try:
                    proc = _run_privileged_cmd(
                        dtoverlay_bin,
                        ("w1-gpio", f"gpiopin={pin}"),
                        sudo_password=sudo_password,
                        timeout=5.0,
                    )
                    if proc.returncode == 0:
                        newly_activated.append(pin)
                    else:
                        err_text = (proc.stderr or proc.stdout).strip()
                        last_error = err_text or f"exit={proc.returncode}"
                        failed_pins.append(pin)
                        lower_err = err_text.lower()
                        if (
                            "password is required" in lower_err
                            or "terminal is required" in lower_err
                            or "sorry, try again" in lower_err
                            or "incorrect password" in lower_err
                        ):
                            auth_failed = True
                            failed_pins.extend(
                                rem_pin for rem_pin in missing_pins[idx + 1 :] if rem_pin not in failed_pins
                            )
                            break
                except (OSError, subprocess.SubprocessError) as exc:
                    last_error = str(exc)
                    failed_pins.append(pin)

            if newly_activated:
                logger.info(
                    "Berhasil mengaktifkan %d port 1-Wire baru secara otomatis: %s",
                    len(newly_activated),
                    ", ".join(f"GPIO {p}" for p in newly_activated),
                )
            if failed_pins:
                hint = (
                    " -> Isi variabel SUDO_PASSWORD di bagian paling atas ds18b20_thingsboard.py dengan password login Raspberry Pi Anda!"
                    if auth_failed
                    else ""
                )
                logger.warning(
                    "Sebagian port gagal diaktifkan otomatis (%s): %s%s",
                    ", ".join(f"GPIO {p}" for p in failed_pins),
                    last_error,
                    hint,
                )

    if not auth_failed and not os.path.isdir(therm_module_dir) and (already_active or newly_activated):
        modprobe_bin = _find_system_binary("modprobe")
        if modprobe_bin and _can_run_privileged():
            try:
                mod_proc = _run_privileged_cmd(
                    modprobe_bin,
                    ("w1-therm",),
                    sudo_password=sudo_password,
                    timeout=5.0,
                )
                if mod_proc.returncode == 0:
                    logger.info("Modul kernel 'w1-therm' berhasil dimuat otomatis.")
                else:
                    mod_err = (mod_proc.stderr or mod_proc.stdout).strip()
                    logger.warning("Gagal memuat modul 'w1-therm' otomatis: %s", mod_err or f"exit={mod_proc.returncode}")
            except (OSError, subprocess.SubprocessError) as exc:
                logger.warning("Gagal menjalankan modprobe w1-therm: %s", exc)

    return newly_activated


def enable_idle_port_pullups(gpio_pins: list[int], sudo_password: str = "") -> Optional[str]:
    """
    Mengaktifkan internal pull-up (~50 kOhm) pada pin `w1-gpio` yang aktif di Raspberry Pi OS.
    Mencegah port yang belum dicolok sensor (floating) memunculkan ghost device `00-xxxx`
    dan menekan beban CPU polling kernel `w1_bus_master*`.
    """
    if not gpio_pins or not sys.platform.startswith("linux"):
        return None

    valid_pins = sorted({pin for pin in gpio_pins if 0 <= pin <= 27})
    if not valid_pins:
        return None

    pins_csv = ",".join(str(pin) for pin in valid_pins)
    for tool_name in ("pinctrl", "raspi-gpio"):
        tool_path = _find_system_binary(tool_name)
        if not tool_path:
            continue
        try:
            proc = subprocess.run(
                [tool_path, "set", pins_csv, "pu"],
                check=False,
                capture_output=True,
                text=True,
                timeout=3.0,
            )
            if proc.returncode == 0:
                return f"{tool_name} set {pins_csv} pu"

            if _can_run_privileged():
                priv_proc = _run_privileged_cmd(
                    tool_path,
                    ("set", pins_csv, "pu"),
                    sudo_password=sudo_password,
                    timeout=5.0,
                )
                if priv_proc.returncode == 0:
                    return f"sudo {tool_name} set {pins_csv} pu"
                stderr_msg = (priv_proc.stderr or priv_proc.stdout).strip()
            else:
                stderr_msg = (proc.stderr or proc.stdout).strip()

            logger.warning(
                "Gagal mengaktifkan internal pull-up otomatis via %s (%s). "
                "Isi SUDO_PASSWORD di atas kode atau jalankan: sudo %s set %s pu",
                tool_name,
                stderr_msg or f"exit={proc.returncode}",
                tool_name,
                pins_csv,
            )
            return None
        except (OSError, subprocess.SubprocessError) as exc:
            logger.debug("Tidak dapat menjalankan %s: %s", tool_name, exc)
    return None


def _collect_hotplug_sysfs_targets(base_dir: str = W1_BASE_DIR) -> list[str]:
    if not os.path.isdir(base_dir):
        return []
    targets: list[str] = []
    pattern = os.path.join(base_dir, "w1_bus_master*")
    for full_path in sorted(glob.glob(pattern), key=_master_sort_key):
        master_dir = Path(full_path)
        for attr_name in ("w1_master_remove", "w1_master_search"):
            attr_file = master_dir / attr_name
            if attr_file.is_file():
                targets.append(str(attr_file))
    return targets


def prepare_fast_hotplug_sysfs(sudo_password: str = "", base_dir: str = W1_BASE_DIR) -> bool:
    """
    Menyesuaikan group ownership atribut `w1_master_search` & `w1_master_remove` (yang sudah
    memiliki mode kernel 0664 / S_IWGRP) ke GID proses saat ini sekali saja saat startup,
    sehingga pemindaian instan saat pindah colokan pin berjalan 0ms dari Python tanpa spawn sudo berulang.
    """
    if not sys.platform.startswith("linux"):
        return False
    targets = _collect_hotplug_sysfs_targets(base_dir=base_dir)
    if not targets:
        return False
    if all(os.access(path_str, os.W_OK) for path_str in targets):
        return True
    if not _can_run_privileged():
        return False

    current_gid = getattr(os, "getgid", lambda: -1)()
    if current_gid < 0:
        return False

    helper_code = (
        "import json, os, sys\n"
        "gid = int(sys.argv[1])\n"
        "for p in json.loads(sys.argv[2]):\n"
        "    try:\n"
        "        os.chown(p, -1, gid)\n"
        "    except OSError:\n"
        "        pass\n"
    )
    try:
        proc = _run_privileged_cmd(
            sys.executable,
            ("-c", helper_code, str(current_gid), json.dumps(targets)),
            sudo_password=sudo_password,
            timeout=5.0,
        )
        if proc.returncode == 0 and all(os.access(path_str, os.W_OK) for path_str in targets):
            return True
        err_text = (proc.stderr or proc.stdout).strip()
        if "password is required" in err_text.lower() or "terminal is required" in err_text.lower():
            logger.warning(
                "Mode pindah port instan butuh izin tulis sysfs (sudo meminta password) -> "
                "isi variabel SUDO_PASSWORD di atas kode agar pindah port cukup ~1 detik."
            )
        elif err_text:
            logger.warning("Gagal menyiapkan fast hotplug sysfs: %s", err_text)
        return False
    except (OSError, subprocess.SubprocessError):
        return False


def trigger_fast_w1_rescan(
    stale_sensor_ids: Sequence[str] = (),
    sudo_password: str = "",
    base_dir: str = W1_BASE_DIR,
) -> bool:
    """
    Memangkas jeda pindah port dari 10-100 detik menjadi ~1 detik:
      1) Menulis `<sensor_id>` ke `w1_master_remove` pada port lama yang sudah dicabut agar kunci ID langsung lepas.
      2) Menulis `-1` ke seluruh `w1_master_search` untuk memanggil `wake_up_process()` di kernel agar ke-17 port
         memotong tidur 10 detiknya dan memindai serentak saat itu juga.
    """
    if not sys.platform.startswith("linux") or not os.path.isdir(base_dir):
        return False

    writes: list[tuple[str, str]] = []
    seen_ops: set[tuple[str, str]] = set()
    pattern = os.path.join(base_dir, "w1_bus_master*")
    master_dirs = [Path(p) for p in sorted(glob.glob(pattern), key=_master_sort_key) if os.path.isdir(p)]

    for sid in stale_sensor_ids:
        clean_sid = sid.strip()
        if not clean_sid:
            continue
        for master_dir in master_dirs:
            slaves_file = master_dir / "w1_master_slaves"
            remove_file = master_dir / "w1_master_remove"
            if not remove_file.is_file() or not slaves_file.is_file():
                continue
            try:
                listed = {line.strip() for line in slaves_file.read_text(encoding="utf-8").splitlines()}
            except OSError:
                listed = set()
            if clean_sid in listed:
                op = (str(remove_file), f"{clean_sid}\n")
                if op not in seen_ops:
                    seen_ops.add(op)
                    writes.append(op)

        slave_path = Path(base_dir) / clean_sid
        if slave_path.exists():
            try:
                owner_master = slave_path.resolve().parent
                remove_file = owner_master / "w1_master_remove"
                if remove_file.is_file():
                    op = (str(remove_file), f"{clean_sid}\n")
                    if op not in seen_ops:
                        seen_ops.add(op)
                        writes.append(op)
            except OSError:
                pass

    for master_dir in master_dirs:
        search_file = master_dir / "w1_master_search"
        if search_file.is_file():
            op = (str(search_file), "-1\n")
            if op not in seen_ops:
                seen_ops.add(op)
                writes.append(op)

    if not writes:
        return False

    pending_priv_writes: list[tuple[str, str]] = []
    for path_str, payload in writes:
        try:
            Path(path_str).write_text(payload, encoding="utf-8")
        except OSError:
            pending_priv_writes.append((path_str, payload))

    if not pending_priv_writes:
        return True

    if not _can_run_privileged():
        return False

    current_gid = getattr(os, "getgid", lambda: -1)()
    helper_code = (
        "import json, os, pathlib, sys\n"
        "gid = int(sys.argv[1])\n"
        "for p, val in json.loads(sys.argv[2]):\n"
        "    try:\n"
        "        if gid >= 0:\n"
        "            os.chown(p, -1, gid)\n"
        "        pathlib.Path(p).write_text(val, encoding='utf-8')\n"
        "    except OSError:\n"
        "        pass\n"
    )
    try:
        proc = _run_privileged_cmd(
            sys.executable,
            ("-c", helper_code, str(current_gid), json.dumps(pending_priv_writes)),
            sudo_password=sudo_password,
            timeout=4.0,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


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


def _is_all_zero_w1_scratchpad(content: str) -> bool:
    """
    Mendeteksi pembacaan palsu `00 00 00 00 00 00 00 00 00 : crc=00 YES` + `t=0`
    yang muncul di kernel `w1_therm` ketika jalur DATA (sering terjadi di GPIO 4)
    berada pada level LOW / floating setelah sensor dicabut.
    Pada sensor DS18 asli, byte konfigurasi/reserved scratchpad tidak pernah seluruhnya 0x00.
    """
    lines = [line.strip() for line in content.strip().splitlines() if line.strip()]
    if not lines:
        return False
    hex_part = lines[0].split(":", 1)[0].strip()
    tokens = hex_part.split()
    return len(tokens) >= 8 and all(tok == "00" for tok in tokens)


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

    if _is_all_zero_w1_scratchpad(content):
        raise DS18SensorError(
            "Sensor tidak merespons / jalur DATA LOW (scratchpad 00 semua -> palsu 0.00°C)."
        )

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


def _read_single_slave_temp_c(
    target_id: str,
    base_dir: str = W1_BASE_DIR,
    retries: int = 3,
) -> float:
    slave_file = Path(base_dir) / target_id / "w1_slave"
    if not slave_file.is_file():
        raise DS18DisconnectedError(target_id, f"File sensor '{slave_file}' tidak ditemukan (sensor dicabut/pindah port).")

    last_err: Optional[Exception] = None
    empty_count = 0
    for attempt in range(1, retries + 1):
        try:
            raw_text = slave_file.read_text(encoding="utf-8")
            if not raw_text.strip():
                empty_count += 1
                if empty_count >= 2 or retries <= 1:
                    raise DS18DisconnectedError(
                        target_id,
                        f"Sensor {target_id} tidak merespons di port lama (w1_slave kosong).",
                    )
                time.sleep(0.06)
                continue
            if _is_all_zero_w1_scratchpad(raw_text):
                raise DS18DisconnectedError(
                    target_id,
                    f"Sensor {target_id} terputus dari port lama (scratchpad 00 semua / palsu 0.00°C).",
                )
            return parse_w1_slave_content(raw_text)
        except DS18DisconnectedError:
            raise
        except FileNotFoundError as exc:
            raise DS18DisconnectedError(
                target_id,
                f"Sensor {target_id} baru saja dilepas dari port lama.",
            ) from exc
        except (OSError, ValueError, DS18SensorError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(0.25)

    raise DS18SensorError(f"Gagal membaca sensor {target_id} setelah {retries} percobaan: {last_err}")


def _collect_sensor_candidates(
    masters: list[W1MasterBus],
    sensor_id: Optional[str],
    gpio_pin: int,
    base_dir: str,
) -> list[tuple[str, Optional[int]]]:
    sensor_to_pin: dict[str, Optional[int]] = {}
    for master in masters:
        for sid in master.sensor_ids:
            sensor_to_pin[sid] = master.gpio_pin

    active_pins = [m.gpio_pin for m in masters if m.gpio_pin is not None]

    if sensor_id:
        if gpio_pin > 0 and sensor_id in sensor_to_pin and sensor_to_pin[sensor_id] not in (None, gpio_pin):
            raise DS18SensorError(
                f"Sensor {sensor_id} terdeteksi di GPIO {sensor_to_pin[sensor_id]}, "
                f"bukan di GPIO {gpio_pin} yang dikunci."
            )
        if not (Path(base_dir) / sensor_id).is_dir():
            return []
        return [(sensor_id, sensor_to_pin.get(sensor_id, gpio_pin if gpio_pin > 0 else None))]

    candidates: list[tuple[str, Optional[int]]] = []
    seen: set[str] = set()
    has_mapped_pins = bool(active_pins)

    for master in masters:
        if gpio_pin > 0 and has_mapped_pins and master.gpio_pin != gpio_pin:
            continue
        for sid in master.sensor_ids:
            if sid not in seen:
                seen.add(sid)
                candidates.append((sid, master.gpio_pin))

    if not (gpio_pin > 0 and has_mapped_pins):
        for sid in discover_ds18_sensors(base_dir=base_dir):
            if sid not in seen:
                seen.add(sid)
                fallback_pin = sensor_to_pin.get(sid, gpio_pin if gpio_pin > 0 else None)
                candidates.append((sid, fallback_pin))

    return candidates


def _wait_for_reattached_sensors(
    base_dir: str = W1_BASE_DIR,
    timeout_sec: float = 0.65,
    poll_step: float = 0.05,
) -> bool:
    deadline = time.monotonic() + timeout_sec
    while time.monotonic() < deadline:
        sensors = discover_ds18_sensors(base_dir=base_dir)
        if any((Path(base_dir) / sid / "w1_slave").is_file() for sid in sensors):
            return True
        time.sleep(poll_step)
    sensors = discover_ds18_sensors(base_dir=base_dir)
    return any((Path(base_dir) / sid / "w1_slave").is_file() for sid in sensors)


def read_all_ds18_temperatures(
    sensor_id: Optional[str] = None,
    gpio_pin: int = 0,
    base_dir: str = W1_BASE_DIR,
    retries: int = 3,
    fast_hotplug: bool = True,
    sudo_password: str = "",
) -> list[SensorReading]:
    """
    Membaca suhu (°C) dari seluruh sensor DS18x20 yang tercolok di port 1-Wire mana pun.
    Jika `fast_hotplug=True` dan sensor baru saja dipindah antar port GPIO, otomatis melepas
    kunci ID dari port lama (`w1_master_remove`) dan membangunkan scan semua port (`w1_master_search`)
    sehingga langsung terbaca di port baru dalam ~1 detik tanpa menunggu TTL 100 detik kernel.
    """
    if not os.path.isdir(base_dir):
        pin_hint = gpio_pin if gpio_pin > 0 else 17
        raise DS18SensorError(
            f"Direktori 1-Wire '{base_dir}' tidak ditemukan.\n"
            f"Pastikan overlay 1-Wire sudah diaktifkan di config.txt (atau jalankan sementara: "
            f"sudo dtoverlay w1-gpio gpiopin={pin_hint} && sudo modprobe w1-therm)."
        )

    masters = discover_w1_masters(base_dir=base_dir)
    active_pins = [m.gpio_pin for m in masters if m.gpio_pin is not None]
    candidates = _collect_sensor_candidates(
        masters=masters,
        sensor_id=sensor_id,
        gpio_pin=gpio_pin,
        base_dir=base_dir,
    )

    if not candidates and fast_hotplug:
        if trigger_fast_w1_rescan(sudo_password=sudo_password, base_dir=base_dir):
            if _wait_for_reattached_sensors(base_dir=base_dir, timeout_sec=0.55):
                masters = discover_w1_masters(base_dir=base_dir)
                active_pins = [m.gpio_pin for m in masters if m.gpio_pin is not None]
                candidates = _collect_sensor_candidates(
                    masters=masters,
                    sensor_id=sensor_id,
                    gpio_pin=gpio_pin,
                    base_dir=base_dir,
                )

    if not candidates:
        ports_desc = (
            f"GPIO {gpio_pin}"
            if gpio_pin > 0
            else (
                f"port GPIO aktif {active_pins}"
                if active_pins
                else f"bus '{base_dir}'"
            )
        )
        raise DS18NoSensorFoundError(
            f"Belum ada sensor DS18x20 yang terdeteksi pada {ports_desc}.\n"
            f"Tinggal colok sensor DS18B20 ke salah satu port GPIO aktif dan pastikan:\n"
            f"  - VDD ke 3.3V (Pin 1/17), GND ke GND, DATA ke salah satu port GPIO 1-Wire aktif\n"
            f"  - Resistor pull-up 4.7 kOhm terpasang antara VDD (3.3V) dan DATA pada kabel/modul sensor"
        )

    readings: list[SensorReading] = []
    stale_ids: list[str] = []
    errors: list[str] = []
    for sid, detected_pin in candidates:
        try:
            temp_c = _read_single_slave_temp_c(target_id=sid, base_dir=base_dir, retries=retries)
            readings.append(
                SensorReading(
                    sensor_id=sid,
                    temperature_c=temp_c,
                    gpio_pin=detected_pin,
                )
            )
        except DS18DisconnectedError as exc:
            stale_ids.append(exc.sensor_id)
            errors.append(str(exc))
        except DS18SensorError as exc:
            errors.append(str(exc))

    if stale_ids and fast_hotplug:
        if trigger_fast_w1_rescan(
            stale_sensor_ids=stale_ids,
            sudo_password=sudo_password,
            base_dir=base_dir,
        ):
            _wait_for_reattached_sensors(base_dir=base_dir, timeout_sec=0.65)
            if not readings:
                return read_all_ds18_temperatures(
                    sensor_id=sensor_id,
                    gpio_pin=gpio_pin,
                    base_dir=base_dir,
                    retries=retries,
                    fast_hotplug=False,
                    sudo_password=sudo_password,
                )

    if not readings:
        if stale_ids and len(stale_ids) == len(errors):
            raise DS18DisconnectedError(stale_ids[0], "\n".join(errors))
        raise DS18SensorError("\n".join(errors))

    for err_msg in errors:
        logger.warning("Sebagian sensor tidak merespons (sudah dilepas dari bus lama): %s", err_msg)

    return readings


def read_ds18_temperature_c(
    sensor_id: Optional[str] = None,
    gpio_pin: int = 0,
    base_dir: str = W1_BASE_DIR,
    retries: int = 3,
) -> tuple[str, float]:
    """
    Membaca suhu (°C) dari satu sensor DS18B20 melalui sysfs kernel 1-Wire.
    Mengembalikan tuple `(sensor_id, temperature_celsius)`.
    """
    readings = read_all_ds18_temperatures(
        sensor_id=sensor_id,
        gpio_pin=gpio_pin,
        base_dir=base_dir,
        retries=retries,
    )
    first = readings[0]
    return first.sensor_id, first.temperature_c


def _candidate_vendor_dirs() -> list[Path]:
    candidates: list[Path] = []
    module_file = globals().get("__file__")
    if isinstance(module_file, str) and module_file.strip():
        try:
            candidates.append(Path(module_file).resolve().parent / ".vendor")
        except OSError:
            pass
    try:
        candidates.append(Path.home() / ".cache" / "rpi4-ds18b20-thingsboard" / "vendor")
    except (RuntimeError, OSError):
        pass
    try:
        cwd_vendor = Path.cwd().resolve() / ".vendor"
        if cwd_vendor not in candidates:
            candidates.append(cwd_vendor)
    except OSError:
        pass
    return candidates


def _activate_existing_vendor_dirs() -> None:
    for vendor_dir in _candidate_vendor_dirs():
        if vendor_dir.is_dir():
            vendor_str = str(vendor_dir)
            if vendor_str not in sys.path:
                sys.path.insert(0, vendor_str)


def _select_writable_vendor_dir() -> Path:
    candidates = _candidate_vendor_dirs()
    for vendor_dir in candidates:
        parent = vendor_dir if vendor_dir.is_dir() else vendor_dir.parent
        try:
            parent.mkdir(parents=True, exist_ok=True)
            if os.access(parent, os.W_OK):
                return vendor_dir
        except OSError:
            continue
    return Path.cwd() / ".vendor"


def _clear_partial_paho_modules() -> None:
    for mod_name in [key for key in sys.modules if key == "paho" or key.startswith("paho.")]:
        sys.modules.pop(mod_name, None)
    importlib.invalidate_caches()


def ensure_paho_mqtt_module(auto_install: bool = True, sudo_password: str = "") -> Any:
    """
    Memuat modul `paho.mqtt.client`. Jika belum terpasang dan `auto_install=True`,
    menginstal otomatis secara aman:
      1) `python -m pip install --target <.vendor> paho-mqtt` (tanpa sudo & lolos PEP 668 Bookworm).
      2) Fallback Linux `sudo apt-get install -y python3-paho-mqtt` (mendukung `SUDO_PASSWORD`).
    """
    _activate_existing_vendor_dirs()
    try:
        import paho.mqtt.client as mqtt  # type: ignore[import-not-found]
        return mqtt
    except ImportError as initial_exc:
        if not auto_install:
            raise RuntimeError(
                "Paket 'paho-mqtt' belum terinstal (auto-install dinonaktifkan). "
                "Aktifkan AUTO_INSTALL_PAHO_MQTT = True atau ubah THINGSBOARD_PROTOCOL = 'http'."
            ) from initial_exc

    errors: list[str] = []
    vendor_dir = _select_writable_vendor_dir()
    logger.info(
        "Paket 'paho-mqtt' belum terpasang. Menginstal otomatis ke '%s' (tanpa sudo, aman PEP 668)...",
        vendor_dir,
    )
    try:
        pip_proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pip",
                "install",
                "--quiet",
                "--disable-pip-version-check",
                "--no-input",
                "--target",
                str(vendor_dir),
                "paho-mqtt",
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=90.0,
        )
        if pip_proc.returncode == 0:
            vendor_str = str(vendor_dir)
            if vendor_str not in sys.path:
                sys.path.insert(0, vendor_str)
            _clear_partial_paho_modules()
            import paho.mqtt.client as mqtt  # type: ignore[import-not-found]
            logger.info("Berhasil menginstal otomatis 'paho-mqtt' ke '%s'.", vendor_dir)
            return mqtt
        pip_err = (pip_proc.stderr or pip_proc.stdout).strip().splitlines()
        errors.append(f"pip: {pip_err[-1] if pip_err else f'exit={pip_proc.returncode}'}")
    except (OSError, subprocess.SubprocessError, ImportError) as exc:
        errors.append(f"pip: {exc}")

    if sys.platform.startswith("linux"):
        apt_bin = _find_system_binary("apt-get")
        if apt_bin and _can_run_privileged():
            logger.info("Mencoba fallback instalasi otomatis 'python3-paho-mqtt' via apt-get...")
            try:
                apt_proc = _run_privileged_cmd(
                    apt_bin,
                    ("install", "-y", "python3-paho-mqtt"),
                    sudo_password=sudo_password,
                    timeout=90.0,
                    extra_env={"DEBIAN_FRONTEND": "noninteractive"},
                )
                if apt_proc.returncode == 0:
                    dist_pkgs = "/usr/lib/python3/dist-packages"
                    if os.path.isdir(dist_pkgs) and dist_pkgs not in sys.path:
                        sys.path.append(dist_pkgs)
                    _clear_partial_paho_modules()
                    import paho.mqtt.client as mqtt  # type: ignore[import-not-found]
                    logger.info("Berhasil menginstal otomatis 'python3-paho-mqtt' via apt-get.")
                    return mqtt
                apt_err = (apt_proc.stderr or apt_proc.stdout).strip().splitlines()
                errors.append(f"apt-get: {apt_err[-1] if apt_err else f'exit={apt_proc.returncode}'}")
            except (OSError, subprocess.SubprocessError, ImportError) as exc:
                errors.append(f"apt-get: {exc}")

    detail = "; ".join(errors) if errors else "installer tidak tersedia"
    raise RuntimeError(f"Auto-install 'paho-mqtt' tidak berhasil ({detail})")


class ThingsBoardPublisher:
    """Pengirim telemetri ke ThingsBoard menggunakan MQTT atau HTTP REST API."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._mqtt_client: Any = None
        self._connected = False

    def connect(self) -> None:
        if not self.config.token or self.config.token == "GANTI_DENGAN_ACCESS_TOKEN_DEVICE_ANDA":
            raise ValueError(
                "THINGSBOARD_TOKEN belum diisi! Ganti nilai THINGSBOARD_TOKEN di bagian paling atas "
                "kode ds18b20_thingsboard.py dengan Access Token Device ThingsBoard Anda."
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

    def _activate_http_fallback(self, reason: str) -> None:
        http_host, http_port, http_tls = _resolve_http_endpoint(
            server_url=self.config.server_url,
            explicit_host=self.config.explicit_host,
            explicit_port=None,
            force_tls=self.config.use_tls,
        )
        self.config.protocol = "http"
        self.config.host = http_host
        self.config.port = http_port
        self.config.use_tls = http_tls
        logger.warning(
            "%s -> Otomatis beralih ke protokol HTTP/HTTPS (%s/api/v1/<TOKEN>/telemetry) tanpa paket tambahan.",
            reason,
            self._build_http_base_url(),
        )

    def _connect_mqtt(self) -> None:
        try:
            mqtt = ensure_paho_mqtt_module(
                auto_install=self.config.auto_install_mqtt,
                sudo_password=self.config.sudo_password,
            )
        except RuntimeError as exc:
            if self.config.auto_fallback_http:
                self._activate_http_fallback(str(exc))
                return
            raise

        pin_suffix = f"gpio{self.config.gpio_pin}" if self.config.gpio_pin > 0 else "multiport"
        # Kompatibel penuh dengan paho-mqtt v2.x maupun v1.x
        if hasattr(mqtt, "CallbackAPIVersion"):
            client = mqtt.Client(
                callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
                client_id=f"rpi4-ds18-{pin_suffix}",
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
            client = mqtt.Client(client_id=f"rpi4-ds18-{pin_suffix}")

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


def _parse_gpio_pins_csv(raw_csv: str) -> tuple[int, ...]:
    """Mem-parsing string daftar pin BCM (contoh: '17,18,19' atau '5,6,12-13,16-27')."""
    pins: list[int] = []
    seen: set[int] = set()
    for token in raw_csv.split(","):
        part = token.strip()
        if not part:
            continue
        if "-" in part:
            bounds = part.split("-", 1)
            start_pin, end_pin = int(bounds[0].strip()), int(bounds[1].strip())
            if start_pin > end_pin:
                raise ValueError(f"Rentang GPIO terbalik: '{part}'")
            pin_iter = range(start_pin, end_pin + 1)
        else:
            pin_iter = range(int(part), int(part) + 1)

        for pin in pin_iter:
            if pin < 2 or pin > 27:
                raise ValueError(
                    f"Nomor BCM GPIO {pin} tidak valid untuk 1-Wire (gunakan BCM 2..27; GPIO 0 & 1 khusus EEPROM)."
                )
            if pin not in seen:
                seen.add(pin)
                pins.append(pin)

    if not pins:
        raise ValueError("Daftar --gpio-pins tidak boleh kosong.")
    return tuple(pins)


def _extract_hostname(url_or_host: str) -> str:
    """Mengekstrak hostname murni dari URL (misal https://eu.thingsboard.cloud -> eu.thingsboard.cloud)."""
    cleaned = url_or_host.strip()
    if "://" in cleaned:
        parsed = urllib.parse.urlsplit(cleaned)
        return parsed.hostname or cleaned
    return cleaned.split("/")[0].split(":")[0]


def _resolve_http_endpoint(
    server_url: str,
    explicit_host: Optional[str] = None,
    explicit_port: Optional[int] = None,
    force_tls: bool = False,
) -> tuple[str, int, bool]:
    """Menentukan tuple `(host, port, use_tls)` untuk endpoint HTTP/HTTPS ThingsBoard."""
    target_url = explicit_host if (explicit_host and "://" in explicit_host) else server_url
    parsed_url = (
        urllib.parse.urlsplit(target_url)
        if "://" in target_url
        else urllib.parse.urlsplit(f"{'https' if force_tls else 'http'}://{target_url}")
    )
    url_is_https = parsed_url.scheme.lower() == "https"
    if explicit_host and "://" not in explicit_host:
        resolved_host = _extract_hostname(explicit_host)
        use_tls = force_tls
        default_http_port = 443 if use_tls else 8080
    else:
        resolved_host = parsed_url.hostname or _extract_hostname(target_url)
        use_tls = force_tls or url_is_https
        default_http_port = parsed_url.port or (443 if use_tls else 80)

    resolved_port = explicit_port if explicit_port is not None else default_http_port
    return resolved_host, resolved_port, use_tls


def build_config(argv: Optional[list[str]] = None) -> AppConfig:
    parser = argparse.ArgumentParser(
        description="Pembaca Sensor Suhu DS18B20 Multi-Port Raspberry Pi 4 ke ThingsBoard"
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
        "--sudo-password",
        default=SUDO_PASSWORD or os.environ.get("RPI_SUDO_PASSWORD", ""),
        help="Password sudo Raspberry Pi untuk auto-overlay dtoverlay/modprobe (default: SUDO_PASSWORD)",
    )
    parser.add_argument(
        "--gpio-pin",
        type=int,
        default=W1_GPIO_PIN,
        help=(
            "Nomor BCM GPIO 1-Wire: 0 = auto-scan semua port aktif / tinggal colok "
            f"(default: {W1_GPIO_PIN}), atau isi nomor spesifik mis. 17"
        ),
    )
    parser.add_argument(
        "--gpio-pins",
        default=None,
        help=(
            "Daftar BCM GPIO yang otomatis diaktifkan saat Run, pisahkan koma/rentang "
            "(contoh: 4,17,18,19 atau 4-6,12-13,16-27). Default mengikuti W1_GPIO_PINS."
        ),
    )
    parser.add_argument(
        "--no-auto-overlay",
        action="store_true",
        help="Nonaktifkan pengaktifan otomatis dtoverlay w1-gpio & modprobe w1-therm saat startup",
    )
    parser.add_argument(
        "--no-auto-pullup",
        action="store_true",
        help="Nonaktifkan pengaktifan internal pull-up (~50k) otomatis pada port 1-Wire yang kosong",
    )
    parser.add_argument(
        "--no-fast-hotplug",
        action="store_true",
        help="Nonaktifkan percepatan deteksi pindah port instan (w1_master_remove & w1_master_search)",
    )
    parser.add_argument(
        "--no-auto-install",
        action="store_true",
        help="Nonaktifkan auto-install paket paho-mqtt saat belum terpasang",
    )
    parser.add_argument(
        "--no-http-fallback",
        action="store_true",
        help="Jangan otomatis beralih ke protokol HTTP/HTTPS jika instalasi paho-mqtt gagal",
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
        "--once",
        action="store_true",
        help="Baca & kirim satu kali saja lalu keluar",
    )

    args = parser.parse_args(argv)

    if args.gpio_pin < 0 or args.gpio_pin > 27 or args.gpio_pin in (1,):
        raise ValueError(f"--gpio-pin harus bernilai 0 (auto semua port) atau BCM 2..27, diterima: {args.gpio_pin}")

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
        resolved_host, resolved_port, use_tls = _resolve_http_endpoint(
            server_url=args.server_url,
            explicit_host=args.host,
            explicit_port=args.port,
            force_tls=args.tls,
        )

    if args.gpio_pins is not None:
        resolved_gpio_pins = _parse_gpio_pins_csv(args.gpio_pins)
    else:
        resolved_gpio_pins = tuple(dict.fromkeys(int(p) for p in W1_GPIO_PINS))
        for pin in resolved_gpio_pins:
            if pin < 2 or pin > 27:
                raise ValueError(f"Pin {pin} di W1_GPIO_PINS tidak valid (gunakan BCM 2..27).")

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
        once=args.once,
        gpio_pins=resolved_gpio_pins,
        auto_overlay=AUTO_ENABLE_W1_OVERLAY and not args.no_auto_overlay,
        auto_pullup=AUTO_PULL_UP_IDLE_PORTS and not args.no_auto_pullup,
        fast_hotplug=FAST_HOTPLUG_SCAN and not args.no_fast_hotplug,
        hotplug_poll_interval=max(0.2, float(FAST_HOTPLUG_POLL_INTERVAL)),
        auto_install_mqtt=AUTO_INSTALL_PAHO_MQTT and not args.no_auto_install,
        auto_fallback_http=AUTO_FALLBACK_HTTP and not args.no_http_fallback,
        sudo_password=args.sudo_password,
        explicit_host=args.host,
    )


def build_telemetry_payload(readings: list[SensorReading], fallback_pin: int = 0) -> dict[str, Any]:
    """
    Menyusun payload JSON ThingsBoard yang bersih — hanya mengirim nilai suhu dalam
    derajat Celcius (`temperature_c`) dan Fahrenheit (`temperature_f`).
    """
    _ = fallback_pin
    primary_c = readings[0].temperature_c
    telemetry: dict[str, Any] = {
        "temperature_c": round(primary_c, 2),
        "temperature_f": round((primary_c * 9.0 / 5.0) + 32.0, 2),
    }
    if len(readings) > 1:
        for idx, item in enumerate(readings[1:], start=2):
            telemetry[f"temperature_{idx}_c"] = round(item.temperature_c, 2)
            telemetry[f"temperature_{idx}_f"] = round((item.temperature_c * 9.0 / 5.0) + 32.0, 2)
    return telemetry


def _sensor_pin_cache_path() -> Optional[Path]:
    try:
        return Path.home() / ".cache" / "rpi4-ds18b20-thingsboard" / "last_sensor_pins.json"
    except (RuntimeError, OSError):
        return None


def _load_cached_sensor_pins(cache_file: Optional[Path] = None) -> dict[str, int]:
    target = cache_file if cache_file is not None else _sensor_pin_cache_path()
    if target is None or not target.is_file():
        return {}
    try:
        raw_data = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw_data, dict):
            return {
                str(k): int(v)
                for k, v in raw_data.items()
                if isinstance(k, str) and isinstance(v, int) and not isinstance(v, bool)
            }
    except (OSError, ValueError, TypeError):
        pass
    return {}


def _save_cached_sensor_pins(pin_map: dict[str, int], cache_file: Optional[Path] = None) -> None:
    target = cache_file if cache_file is not None else _sensor_pin_cache_path()
    if target is None:
        return
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(pin_map, sort_keys=True), encoding="utf-8")
    except OSError:
        pass


def check_gpio_pin_transitions(
    readings: Sequence[SensorReading],
    known_pins: dict[str, int],
    cache_file: Optional[Path] = None,
) -> list[tuple[str, int, int]]:
    """
    Mendeteksi perpindahan pin GPIO pada tiap sensor dibanding posisi terakhirnya.
    Memperbarui `known_pins` (serta cache disk) sehingga setiap pindah pin hanya
    dilaporkan tepat 1 kali sebagai tuple `(sensor_id, old_pin, new_pin)`.
    """
    transitions: list[tuple[str, int, int]] = []
    changed = False
    for item in readings:
        if item.gpio_pin is None:
            continue
        prev_pin = known_pins.get(item.sensor_id)
        if prev_pin is not None and prev_pin != item.gpio_pin:
            transitions.append((item.sensor_id, prev_pin, item.gpio_pin))
        if prev_pin != item.gpio_pin:
            known_pins[item.sensor_id] = item.gpio_pin
            changed = True

    if changed:
        _save_cached_sensor_pins(known_pins, cache_file=cache_file)
    return transitions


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

    pin_mode_label = (
        "AUTO-ALL-PORTS (Tinggal Colok)"
        if config.gpio_pin == 0
        else f"GPIO BCM={config.gpio_pin}"
    )
    logger.info(
        "Memulai pembaca DS18x20 | Mode Pin=%s | Protokol=%s | Interval=%.1fs",
        pin_mode_label,
        config.protocol.upper(),
        config.interval,
    )

    if config.auto_overlay:
        target_overlay_pins = (
            (config.gpio_pin,) if config.gpio_pin > 0 else config.gpio_pins
        )
        newly_activated = ensure_w1_kernel_overlays(
            target_pins=target_overlay_pins,
            sudo_password=config.sudo_password,
        )
    else:
        newly_activated = []

    masters = discover_w1_masters()
    known_sensor_pins = _load_cached_sensor_pins()
    for master in masters:
        if master.gpio_pin is not None:
            for sid in master.sensor_ids:
                known_sensor_pins.setdefault(sid, master.gpio_pin)

    active_pins = [m.gpio_pin for m in masters if m.gpio_pin is not None]
    if not active_pins:
        active_pins = discover_platform_w1_pins()
    if active_pins:
        logger.info(
            "Port GPIO 1-Wire aktif di kernel (%d port, siap tinggal colok): %s",
            len(active_pins),
            ", ".join(f"GPIO {p}" for p in active_pins),
        )
        if config.auto_pullup:
            pullup_cmd = enable_idle_port_pullups(
                active_pins,
                sudo_password=config.sudo_password,
            )
            if pullup_cmd:
                logger.info(
                    "Internal pull-up (~50k) diaktifkan pada semua port 1-Wire kosong (%s)",
                    pullup_cmd,
                )
        if config.fast_hotplug:
            if prepare_fast_hotplug_sysfs(sudo_password=config.sudo_password):
                logger.info("Mode deteksi pindah port instan (~1 detik) aktif pada semua bus 1-Wire.")

    if config.fast_hotplug and not discover_ds18_sensors():
        trigger_fast_w1_rescan(sudo_password=config.sudo_password)
        _wait_for_reattached_sensors(timeout_sec=0.6)
    elif newly_activated and not discover_ds18_sensors():
        logger.info("Menunggu inisialisasi bus 1-Wire pada port yang baru diaktifkan...")
        _wait_for_reattached_sensors(timeout_sec=1.5)

    sensors = discover_ds18_sensors()
    if sensors:
        logger.info("Sensor DS18x20 terdeteksi saat ini: %s", ", ".join(sensors))
    else:
        logger.info("Belum ada sensor tercolok. Silakan colok sensor DS18B20 ke port GPIO aktif mana saja...")

    publisher = ThingsBoardPublisher(config)
    try:
        publisher.connect()
    except KeyboardInterrupt:
        logger.info("Dihentikan oleh pengguna (Stop / Ctrl+C).")
        return 0
    except Exception as exc:  # noqa: BLE001
        logger.error("Gagal menginisialisasi koneksi ThingsBoard: %s", exc)
        return 1

    exit_code = 0
    waiting_for_hotplug = False

    try:
        while _RUNNING:
            cycle_start = time.monotonic()
            next_interval = config.interval
            try:
                readings = read_all_ds18_temperatures(
                    sensor_id=config.sensor_id,
                    gpio_pin=config.gpio_pin,
                    fast_hotplug=config.fast_hotplug,
                    sudo_password=config.sudo_password,
                )

                waiting_for_hotplug = False
                for moved_id, old_pin, new_pin in check_gpio_pin_transitions(readings, known_sensor_pins):
                    logger.info(
                        "[PINDAH GPIO] Sensor %s terdeteksi pindah port dari GPIO %d -> GPIO %d",
                        moved_id,
                        old_pin,
                        new_pin,
                    )

                telemetry = build_telemetry_payload(readings, fallback_pin=config.gpio_pin)
                publisher.publish(telemetry)

                summary_parts = [
                    f"{r.sensor_id}@GPIO{r.gpio_pin if r.gpio_pin is not None else '?'}={r.temperature_c:.2f}°C"
                    for r in readings
                ]
                logger.info(
                    "Terbaca %d sensor [%s] -> ThingsBoard (%s)",
                    len(readings),
                    ", ".join(summary_parts),
                    config.host,
                )
            except (DS18NoSensorFoundError, DS18DisconnectedError) as exc:
                if config.once:
                    logger.error("Kesalahan baca sensor DS18x20:\n%s", exc)
                    exit_code = 1
                    break
                if not waiting_for_hotplug:
                    logger.info(
                        "Sensor dilepas / sedang pindah port — memindai semua port aktif secara instan setiap %.1fs...",
                        config.hotplug_poll_interval if config.fast_hotplug else config.interval,
                    )
                    waiting_for_hotplug = True
                if config.fast_hotplug:
                    next_interval = config.hotplug_poll_interval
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
            sleep_remaining = max(0.0, next_interval - elapsed)
            end_sleep = time.monotonic() + sleep_remaining
            while _RUNNING and time.monotonic() < end_sleep:
                time.sleep(min(0.2, end_sleep - time.monotonic()))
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
