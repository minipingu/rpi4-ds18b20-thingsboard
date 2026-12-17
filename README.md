# Raspberry Pi 4 + Sensor Suhu DS18B20 Multi-Port (Tinggal Colok di Semua Port Bebas) + ThingsBoard IoT

Proyek Python siap pakai untuk membaca satu atau banyak sensor suhu digital **DS18B20** (serta keluarga DS18 lainnya: `DS18S20`, `DS1822`, `DS1825`) pada **Raspberry Pi 4** menggunakan mode **Multi-Port 1-Wire (Plug-and-Play / Tinggal Colok)** di **seluruh 17 port GPIO bebas** (`GPIO 4, 5, 6, 12, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27`), kemudian mengirimkan data telemetri suhu beserta nomor pin GPIO yang terdeteksi secara real-time ke **ThingsBoard** melalui **MQTT** atau **HTTP REST API**.

> [!IMPORTANT]
> ### WAJIB SETUP MULTI-PORT 1-WIRE (TINGGAL COLOK DI SEMUA PORT BEBAS)!
> Sensor DS18B20 **100% WAJIB** menggunakan driver kernel **1-Wire (`w1-gpio` & `w1-therm`)**.
> **JANGAN hanya mengaktifkan 1-Wire lewat `sudo raspi-config`**, karena `raspi-config` hanya mengaktifkan **GPIO 4 saja** sementara 16 port lainnya tetap mati.
>
> **Cara Cepat Mengaktifkan Semua 17 Port GPIO Bebas Sekaligus (Siap Tinggal Colok):**
>
> 1. **Hardware Wajib di Kabel/Modul Sensor:** Gunakan modul DS18B20 yang sudah ber-resistor `4.7 kΩ` (mis. KY-001) **atau** pasang resistor pull-up **`4.7 kΩ`** langsung pada ujung konektor kabel sensor di antara jalur **`VDD (3.3V)`** dan **`DATA`**, sehingga Anda bebas memindah-mindah colokan kabel `DATA` ke port GPIO mana pun.
> 2. **Otomatis Saat Klik Run (`AUTO_ENABLE_W1_OVERLAY = True`):** Anda **tidak wajib** mengedit `config.txt` manual — cukup isi `SUDO_PASSWORD` (jika `sudo` di Raspberry Pi Anda meminta password) dan daftar pin `W1_GPIO_PINS` di bagian paling atas `ds18b20_thingsboard.py`, lalu klik **Run (`▶`)** di Thonny. Program otomatis mengaktifkan `dtoverlay w1-gpio` dan `modprobe w1-therm` untuk semua pin yang belum aktif tanpa perlu reboot.
> 3. **Opsional Setup Permanen Sejak Boot (`config.txt`):** Buka `/boot/firmware/config.txt` *(OS Bookworm)* atau `/boot/config.txt` *(OS Bullseye)* jika ingin ke-17 port sudah aktif sejak awal Raspberry Pi menyala:
>    ```ini
>    dtoverlay=w1-gpio,gpiopin=4
>    dtoverlay=w1-gpio,gpiopin=5
>    dtoverlay=w1-gpio,gpiopin=6
>    dtoverlay=w1-gpio,gpiopin=12
>    dtoverlay=w1-gpio,gpiopin=13
>    dtoverlay=w1-gpio,gpiopin=16
>    dtoverlay=w1-gpio,gpiopin=17
>    dtoverlay=w1-gpio,gpiopin=18
>    dtoverlay=w1-gpio,gpiopin=19
>    dtoverlay=w1-gpio,gpiopin=20
>    dtoverlay=w1-gpio,gpiopin=21
>    dtoverlay=w1-gpio,gpiopin=22
>    dtoverlay=w1-gpio,gpiopin=23
>    dtoverlay=w1-gpio,gpiopin=24
>    dtoverlay=w1-gpio,gpiopin=25
>    dtoverlay=w1-gpio,gpiopin=26
>    dtoverlay=w1-gpio,gpiopin=27
>    ```
> 4. **Atau Tes Langsung Lewat Terminal Tanpa Reboot (Semua 17 Port):**
>    ```bash
>    for p in 4 5 6 12 13 16 17 18 19 20 21 22 23 24 25 26 27; do sudo dtoverlay w1-gpio gpiopin=$p; done && sudo modprobe w1-therm
>    ```
>
> Panduan detail tersedia di bagian **[WAJIB: Cara Setup 1-Wire Selain GPIO 4 Default](#wajib-cara-setup-1-wire-selain-gpio-4-default)**.

---

## Daftar Isi

- [Gambaran Umum Proyek](#gambaran-umum-proyek)
- [Apakah Perlu Setup One-Wire di Raspberry Pi 4](#apakah-perlu-setup-one-wire-di-raspberry-pi-4)
  - [Mengapa Wajib Setup One-Wire](#mengapa-wajib-setup-one-wire)
  - [Mengapa Tidak Cukup Hanya Lewat raspi-config](#mengapa-tidak-cukup-hanya-lewat-raspi-config)
  - [Pilihan Pin GPIO Selain GPIO 4](#pilihan-pin-gpio-selain-gpio-4)
- [Prasyarat dan Persiapan Awal Sebelum Setup](#prasyarat-dan-persiapan-awal-sebelum-setup)
  - [1. Kebutuhan Hardware](#1-kebutuhan-hardware)
  - [2. Persiapan Sistem Operasi dan Paket Raspberry Pi 4](#2-persiapan-sistem-operasi-dan-paket-raspberry-pi-4)
  - [3. Persiapan Jaringan dan Akses Server ThingsBoard](#3-persiapan-jaringan-dan-akses-server-thingsboard)
- [Skema Wiring Rangkaian DS18B20 ke Raspberry Pi 4](#skema-wiring-rangkaian-ds18b20-ke-raspberry-pi-4)
  - [Gambar Visual dan Diagram ASCII](#gambar-visual-dan-diagram-ascii)
  - [Tabel Pemetaan Pin RPi 4 dan Warna Kabel DS18B20](#tabel-pemetaan-pin-rpi-4-dan-warna-kabel-ds18b20)
  - [Peringatan Penting Tegangan 3.3V vs 5V](#peringatan-penting-tegangan-33v-vs-5v)
- [WAJIB: Cara Setup 1-Wire Selain GPIO 4 Default](#wajib-cara-setup-1-wire-selain-gpio-4-default)
  - [Cara A: Setup Permanen Lewat config.txt (Direkomendasikan)](#cara-a-setup-permanen-lewat-configtxt-direkomendasikan)
  - [Cara B: Setup Cepat Satu Baris Perintah (One-Liner)](#cara-b-setup-cepat-satu-baris-perintah-one-liner)
  - [Cara C: Aktifkan Langsung Tanpa Reboot (Sementara)](#cara-c-aktifkan-langsung-tanpa-reboot-sementara)
  - [Cara Mengganti ke Pin GPIO Lain (Misal GPIO 27 atau GPIO 22)](#cara-mengganti-ke-pin-gpio-lain-misal-gpio-27-atau-gpio-22)
  - [Verifikasi Pin 1-Wire dan Sensor Terbaca di Linux](#verifikasi-pin-1-wire-dan-sensor-terbaca-di-linux)
- [Panduan Lengkap Setup ThingsBoard](#panduan-lengkap-setup-thingsboard)
  - [1. Menyiapkan Server atau Akun ThingsBoard](#1-menyiapkan-server-atau-akun-thingsboard)
  - [2. Membuat Device Baru di ThingsBoard](#2-membuat-device-baru-di-thingsboard)
  - [3. Menyalin Access Token Device](#3-menyalin-access-token-device)
  - [4. Verifikasi Data Masuk di Latest Telemetry](#4-verifikasi-data-masuk-di-latest-telemetry)
  - [5. Membuat Dashboard Grafik dan Gauge Real-Time](#5-membuat-dashboard-grafik-dan-gauge-real-time)
  - [6. Opsional Membuat Alarm Suhu Tinggi](#6-opsional-membuat-alarm-suhu-tinggi)
- [Menjalankan Kode di Thonny IDE (Tanpa File .env)](#menjalankan-kode-di-thonny-ide-tanpa-file-env)
  - [1. Instal Paket paho-mqtt untuk Thonny](#1-instal-paket-paho-mqtt-untuk-thonny)
  - [2. Edit Variabel ThingsBoard Langsung di Atas Kode](#2-edit-variabel-thingsboard-langsung-di-atas-kode)
  - [3. Keterangan Jika Menggunakan Server ThingsBoard Berbeda](#3-keterangan-jika-menggunakan-server-thingsboard-berbeda)
  - [4. Klik Run di Thonny dan Mode Belajar](#4-klik-run-di-thonny-dan-mode-belajar)
  - [Opsional: Menjalankan Lewat Terminal atau Otomatis Saat Boot](#opsional-menjalankan-lewat-terminal-atau-otomatis-saat-boot)
- [Troubleshooting Masalah Umum](#troubleshooting-masalah-umum)
- [Struktur Direktori Proyek](#struktur-direktori-proyek)

---

## Gambaran Umum Proyek

Fitur utama script [`ds18b20_thingsboard.py`](./ds18b20_thingsboard.py):

1. **Bebas dari GPIO 4**: Dirancang untuk bekerja dengan bus **1-Wire pada GPIO kustom** seperti **GPIO 17 (Pin Fisik 11)** sehingga GPIO 4 tetap kosong untuk kebutuhan HAT/perangkat lain.
2. **Pembacaan Kernel `sysfs` Murni & Validasi CRC**: Membaca langsung dari `/sys/bus/w1/devices/28-*/w1_slave`, memvalidasi checksum CRC (`YES`), serta menyaring nilai anomali reset sensor (`85.0°C` dan `-127.0°C`) dengan mekanisme *auto-retry*.
3. **Dual-Protocol ThingsBoard**: Mendukung pengiriman telemetri melalui **MQTT** (`paho-mqtt` v1 & v2, *auto-reconnect*) maupun **HTTP REST API** (menggunakan *standard library* Python tanpa paket tambahan).
4. **Mode Uji Lengkap**: Mendukung `--dry-run` (tes baca sensor lokal tanpa ThingsBoard) dan `--simulate` (tes kirim data ke ThingsBoard sebelum sensor fisik terpasang).

---

## Apakah Perlu Setup One-Wire di Raspberry Pi 4

**Jawabannya: YA, WAJIB melakukan setup One-Wire (`1-Wire`), DAN setup-nya memerlukan parameter khusus karena Anda menggunakan pin selain GPIO 4.**

### Mengapa Wajib Setup One-Wire

Sensor keluarga **DS18 (DS18B20 / DS18S20 / DS1822)** adalah sensor digital yang berkomunikasi menggunakan protokol **Dallas/Maxim 1-Wire** — bukan sensor analog, bukan I2C, dan bukan SPI.

- Tanpa mengaktifkan driver kernel Linux **`w1-gpio`** (pengendali jalur data 1-Wire) dan **`w1-therm`** (driver pembacaan suhu keluarga DS18), Raspberry Pi 4 **tidak akan memindai alamat ROM 64-bit sensor** dan folder `/sys/bus/w1/devices/` tidak akan muncul.
- Melakukan *bit-banging* 1-Wire murni dari ruang pengguna (*user-space* Python) di Linux tidak disarankan karena protokol 1-Wire membutuhkan presisi *timing* mikrodetik (`1 µs – 70 µs`) yang sering terganggu oleh penjadwalan proses Linux, sehingga sering gagal CRC. Menggunakan kernel overlay `w1-gpio` jauh lebih stabil.

### Mengapa Tidak Cukup Hanya Lewat raspi-config

> [!WARNING]
> **JANGAN mengandalkan menu `sudo raspi-config` -> `Interface Options` -> `1-Wire`!**
> Menu tersebut hanya menulis `dtoverlay=w1-gpio` tanpa argumen pin, sehingga jalur 1-Wire **terkunci ke GPIO 4 (Pin Fisik 7)** dan sensor di pin lain **tidak akan pernah terdeteksi**.

Perbandingan konfigurasi default vs konfigurasi selain GPIO 4:

| Metode Konfigurasi | Baris di `config.txt` | Pin yang Diaktifkan Kernel | Status di Proyek Ini |
| :--- | :--- | :--- | :--- |
| Menu standar `sudo raspi-config` | `dtoverlay=w1-gpio` | **GPIO 4** (Pin Fisik 7) | **SALAH** (Masih memakai GPIO 4 default) |
| **Custom Device Tree Overlay** | **`dtoverlay=w1-gpio,gpiopin=17`** | **GPIO 17** (Pin Fisik 11) | **BENAR & WAJIB** (Bebas dari GPIO 4) |

> [!NOTE]
> Setelah kernel `w1-gpio` diarahkan ke `gpiopin=17`, Linux tetap memunculkan data sensor di lokasi standar `/sys/bus/w1/devices/28-xxxxxxxxxxxx/w1_slave`. Artinya, **Device Tree Overlay** menangani pengalihan pin fisik selain GPIO 4 di level kernel, sedangkan **Python** membaca hasil konversi suhunya dan mengirimkannya ke ThingsBoard.

### Pilihan Pin GPIO Selain GPIO 4

Dari total 28 pin GPIO pada header 40-pin Raspberry Pi 4 (`BCM 0` s/d `BCM 27`), terdapat **17 port GPIO murni** (termasuk `GPIO 4`) yang bebas fungsi khusus default dan dapat diaktifkan semuanya sekaligus untuk 1-Wire (**mode tinggal colok**):

> [!CAUTION]
> Parameter `gpiopin=` **WAJIB diisi nomor GPIO BCM**, **BUKAN nomor urutan Pin Fisik di papan!**
> Contoh: Untuk **Pin Fisik 11**, tulis **`gpiopin=17`** (karena Pin Fisik 11 adalah **BCM GPIO 17**).

#### 1. Daftar 17 Port GPIO Bebas Default (Direkomendasikan Aktif Semua)

| Pin BCM (`gpiopin=`) | Pin Fisik Header RPi 4 | Pin BCM (`gpiopin=`) | Pin Fisik Header RPi 4 |
| :--- | :--- | :--- | :--- |
| **`GPIO 4`** | **Pin 7** | **`GPIO 20`** | **Pin 38** |
| **`GPIO 5`** | **Pin 29** | **`GPIO 21`** | **Pin 40** |
| **`GPIO 6`** | **Pin 31** | **`GPIO 22`** | **Pin 15** |
| **`GPIO 12`** | **Pin 32** | **`GPIO 23`** | **Pin 16** |
| **`GPIO 13`** | **Pin 33** | **`GPIO 24`** | **Pin 18** |
| **`GPIO 16`** | **Pin 36** | **`GPIO 25`** | **Pin 22** |
| **`GPIO 17`** | **Pin 11** | **`GPIO 26`** | **Pin 37** |
| **`GPIO 18`** | **Pin 12** | **`GPIO 27`** | **Pin 13** |
| **`GPIO 19`** | **Pin 35** | — | — |

#### 2. Daftar Port Opsional & Port yang Wajib Dihindari

| Kelompok Pin BCM | Pin Fisik Header RPi 4 | Status untuk 1-Wire DS18B20 |
| :--- | :--- | :--- |
| `GPIO 7, 8, 9, 10, 11` (SPI0) | Pin `26, 24, 21, 19, 23` | **Opsional (+5 port)** — aman dipakai **hanya jika** SPI dinonaktifkan (`dtparam=spi=on` tidak aktif) |
| `GPIO 0` & `GPIO 1` (ID_SD/SC) | Pin `27` & `28` | **Dilarang** — dicadangkan firmware untuk pembacaan HAT EEPROM saat boot |
| `GPIO 2` & `GPIO 3` (SDA/SCL) | Pin `3` & `5` | **Hindari** — memiliki resistor pull-up fisik permanen `1.8 kΩ` di PCB RPi 4 untuk I2C |
| `GPIO 14` & `GPIO 15` (TX/RX) | Pin `8` & `10` | **Hindari** — dipakai komunikasi Serial / UART console |

---

## Prasyarat dan Persiapan Awal Sebelum Setup

Sebelum menyambungkan sensor dan menjalankan kode, pastikan seluruh prasyarat perangkat keras, sistem operasi, dan jaringan berikut telah siap.

### 1. Kebutuhan Hardware

1. **Raspberry Pi 4 Model B** (RAM 1GB / 2GB / 4GB / 8GB) beserta adaptor daya resmi **USB-C 5V 3A** dan MicroSD minimal 16GB.
2. **Sensor Suhu DS18B20** (pilih salah satu bentuk kemasan):
   - **Tipe Komponen TO-92** (bentuk seperti transistor hitam 3 kaki), **ATAU**
   - **Tipe Waterproof Probe** (ujung stainless steel tahan air dengan kabel 3 warna: Merah, Kuning/Putih, Hitam), **ATAU**
   - **Modul Breakout DS18B20 (KY-001 / sejenis)** yang sudah memiliki resistor *pull-up* bawaan di papan PCB kecilnya.
3. **Resistor Pull-Up `4.7 kΩ` (1/4 Watt)** — **WAJIB** dipasang antara jalur `3.3V` dan `DATA` (kecuali Anda memakai modul breakout PCB yang sudah tertera memiliki resistor `4.7 kΩ` (`472`) bawaan).
   - *Alternatif darurat:* Jika tidak ada `4.7 kΩ`, nilai antara `3.3 kΩ` hingga `10 kΩ` masih dapat bekerja untuk kabel pendek (`< 2 meter`).
4. **Breadboard & Kabel Jumper** (*Female-to-Male* / *Female-to-Female*).

### 2. Persiapan Sistem Operasi dan Paket Raspberry Pi 4

1. Pastikan Raspberry Pi 4 menjalankan **Raspberry Pi OS** (*Bookworm* Debian 12 atau *Bullseye* Debian 11) dan sudah terhubung ke internet (Wi-Fi atau Ethernet).
2. Buka terminal Raspberry Pi 4 lalu pastikan Python 3, paket MQTT (`python3-paho-mqtt`), **Thonny IDE**, dan `git` sudah terpasang:

   ```bash
   sudo apt update
   sudo apt install -y python3 python3-paho-mqtt thonny git
   ```

3. Pastikan waktu sistem Raspberry Pi 4 tersinkronisasi NTP (penting agar *timestamp* data di ThingsBoard akurat dan sertifikat TLS tidak ditolak):

   ```bash
   timedatectl status
   ```

### 3. Persiapan Jaringan dan Akses Server ThingsBoard

Pastikan jaringan Wi-Fi/LAN Raspberry Pi 4 mengizinkan koneksi keluar (*outbound*) ke salah satu port berikut tergantung protokol yang Anda pilih:

- **MQTT Standar (Default)**: Port TCP **`1883`** (atau **`8883`** jika menggunakan MQTT over TLS).
- **HTTP / HTTPS Alternatif**: Port TCP **`8080`** (server lokal), **`80`** (HTTP), atau **`443`** (HTTPS Cloud). *(Gunakan protokol HTTP jika jaringan kampus/kantor memblokir port MQTT 1883).*

---

## Skema Wiring Rangkaian DS18B20 ke Raspberry Pi 4

> **PENTING:** Matikan Raspberry Pi 4 (`sudo shutdown -h now` dan cabut kabel power USB-C) sebelum merangkai kabel ke pin GPIO untuk mencegah korsleting tak sengaja antar pin `5V` dan `3.3V`.

### Gambar Visual dan Diagram ASCII

![Skema Wiring Raspberry Pi 4 dan DS18B20 di GPIO 17](./wiring_diagram.svg)

**Skema Rangkaian ASCII (Tampilan Sisi Datar TO-92 Menghadap Anda):**

```text
   RASPBERRY PI 4 (40-Pin Header)                        SENSOR DS18B20 (TO-92)
  +-------------------------------+                     (Sisi datar menghadap Anda)
  |  [Pin 1]  3.3V Power  o-------+---------------+          +-----------+
  |  [Pin 2]  5V (JANGAN) o       |               |          |  DS18B20  |
  |  [Pin 3]  GPIO 2      o       |               |          | (Flat)    |
  |  [Pin 4]  5V          o       |               |          +-----+-----+
  |  [Pin 5]  GPIO 3      o      +-+              |            |   |   |
  |  [Pin 6]  GND         o      | | Resistor     |            1   2   3
  |  [Pin 7]  GPIO 4(SKIP)o      | | 4.7 kOhm     |           GND  DQ VDD
  |  [Pin 8]  GPIO 14     o      +-+ (Pull-Up)    |            |   |   |
  |  [Pin 9]  GND         o---+   |               |            |   |   |
  |  [Pin 10] GPIO 15     o   |   |               +------------+---+---+ (Ke Kaki 3 / VDD - Merah)
  |  [Pin 11] GPIO 17     o---|---|----------------------------+---+     (Ke Kaki 2 / DQ  - Kuning)
  |  [Pin 12] GPIO 18     o   |                                |
  +---------------------------+--------------------------------+         (Ke Kaki 1 / GND - Hitam)
```

**Diagram Alur Koneksi:**

```mermaid
flowchart LR
    RPI_3V3["RPi 4 Pin 1 (3.3V)"] ---|"Kabel Merah"| VDD["DS18B20 Pin 3 (VDD)"]
    RPI_GPIO17["RPi 4 Pin 11 (GPIO 17)"] ---|"Kabel Kuning / Putih"| DQ["DS18B20 Pin 2 (DQ / DATA)"]
    RPI_GND["RPi 4 Pin 9 atau Pin 6 (GND)"] ---|"Kabel Hitam"| GND["DS18B20 Pin 1 (GND)"]
    RPI_3V3 ---|"Resistor Pull-Up 4.7 kOhm"| RPI_GPIO17
```

### Tabel Pemetaan Pin RPi 4 dan Warna Kabel DS18B20

| Pin Fisik RPi 4 | Nama Pin / BCM RPi 4 | Kaki DS18B20 (TO-92) | Warna Kabel DS18B20 Waterproof | Keterangan Rangkaian |
| :---: | :--- | :---: | :--- | :--- |
| **Pin 1** | **3.3V DC Power** | **Kaki 3 (VDD)** | **Merah** *(Red)* | Catu daya positif sensor (`3.3V`) |
| **Pin 11** | **GPIO 17** *(Selain GPIO 4)* | **Kaki 2 (DQ / DATA)** | **Kuning** *(kadang Putih/Hijau)* | Jalur komunikasi data **1-Wire** |
| **Pin 9** *(atau Pin 6)* | **GND (Ground)** | **Kaki 1 (GND)** | **Hitam** *(kadang Biru)* | Ground referensi bersama |
| **Pin 1 <-> Pin 11** | **3.3V <-> GPIO 17** | **VDD <-> DQ** | **Merah <-> Kuning** | **Pasang Resistor Pull-Up `4.7 kΩ`** |

### Peringatan Penting Tegangan 3.3V vs 5V

- **JANGAN menghubungkan VCC sensor ke Pin 2 / Pin 4 (`5V`)** jika resistor *pull-up* terhubung ke VCC tersebut!
- Seluruh pin GPIO Raspberry Pi 4 bekerja pada level logika **`3.3V`** dan **TIDAK toleran terhadap tegangan `5V`**. Jika resistor *pull-up* menarik jalur DATA (GPIO 17) ke `5V`, chip SoC Broadcom BCM2711 pada Raspberry Pi 4 dapat rusak permanen.
- DS18B20 bekerja sangat optimal pada rentang tegangan **`3.0V – 5.5V`**, sehingga catu daya **`3.3V` (Pin 1)** sudah 100% sesuai spesifikasi datasheet resmi Dallas/Maxim.

---

## WAJIB: Cara Setup 1-Wire Selain GPIO 4 Default

> [!IMPORTANT]
> **TANPA LANGKAH INI, SENSOR DS18B20 TIDAK AKAN TERBACA SAMA SEKALI!**
> Pilih **Cara A** atau **Cara B** untuk konfigurasi **permanen** (tetap aktif setelah Raspberry Pi 4 mati/nyala ulang), atau gunakan **Cara C** jika ingin mengetes langsung detik ini juga tanpa reboot.

### Cara A: Setup Permanen Lewat config.txt (Direkomendasikan)

1. **Pastikan lokasi file `config.txt` sesuai versi Raspberry Pi OS Anda:**
   - **Raspberry Pi OS Bookworm (Debian 12 / terbaru)**: **`/boot/firmware/config.txt`**
     *(Di OS Bookworm, jangan mengedit `/boot/config.txt` karena file lama tersebut sudah dipindahkan ke `/boot/firmware/config.txt`)*.
   - **Raspberry Pi OS Bullseye / Buster (Debian 11 ke bawah)**: **`/boot/config.txt`**

2. **Buka file konfigurasi menggunakan editor `nano`:**

   ```bash
   # Untuk Raspberry Pi OS Bookworm (Debian 12+ / terbaru):
   sudo nano /boot/firmware/config.txt

   # ATAU khusus jika Anda masih memakai Raspberry Pi OS Bullseye lama:
   # sudo nano /boot/config.txt
   ```

3. **Aktifkan semua 17 port GPIO bebas (termasuk GPIO 4) agar siap tinggal colok:**
   - Jika di dalam file **sudah ada** baris `dtoverlay=w1-gpio` tanpa parameter (bekas `raspi-config`), ubah atau beri komentar `#` agar tidak duplikat dengan `dtoverlay=w1-gpio,gpiopin=4`:

     ```diff
     - dtoverlay=w1-gpio
     + #dtoverlay=w1-gpio
     ```

   - Gulir ke baris paling bawah (di bawah blok `[all]`) lalu tambahkan seluruh port bebas berikut (hapus baris pin tertentu hanya jika pin tersebut dipakai sensor/aktuator lain):

     ```ini
     # Multi-Port 1-Wire (17 GPIO bebas termasuk GPIO 4 - siap tinggal colok)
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

     # Opsional +5 port tambahan (uncomment HANYA jika bus SPI0 tidak dipakai):
     # dtoverlay=w1-gpio,gpiopin=7
     # dtoverlay=w1-gpio,gpiopin=8
     # dtoverlay=w1-gpio,gpiopin=9
     # dtoverlay=w1-gpio,gpiopin=10
     # dtoverlay=w1-gpio,gpiopin=11
     ```

4. **Simpan perubahan dan Reboot Raspberry Pi 4:**
   Tekan `Ctrl + O` -> `Enter` untuk menyimpan, tekan `Ctrl + X` untuk keluar dari `nano`, lalu jalankan:

   ```bash
   sudo reboot
   ```

### Cara B: Setup Cepat Satu Baris Perintah (One-Liner Semua 17 Port)

Jika ingin mendaftarkan ke-17 port bebas ke `config.txt` secara otomatis lewat terminal SSH tanpa mengedit manual (otomatis mendeteksi Bookworm `/boot/firmware/config.txt` maupun Bullseye `/boot/config.txt`):

```bash
CFG="/boot/firmware/config.txt"; [ ! -f "$CFG" ] && CFG="/boot/config.txt"
sudo sed -i 's/^dtoverlay=w1-gpio$/#dtoverlay=w1-gpio/' "$CFG"
for p in 4 5 6 12 13 16 17 18 19 20 21 22 23 24 25 26 27; do
  grep -q "^dtoverlay=w1-gpio,gpiopin=$p$" "$CFG" || echo "dtoverlay=w1-gpio,gpiopin=$p" | sudo tee -a "$CFG" >/dev/null
done
grep '^dtoverlay=w1-gpio' "$CFG"
```

Setelah daftar 17 baris `dtoverlay=w1-gpio,gpiopin=...` tampil, jalankan:

```bash
sudo reboot
```

### Cara C: Aktifkan Langsung Tanpa Reboot (Sementara Semua 17 Port)

Jika ingin mengetes seluruh 17 port lewat terminal detik ini juga tanpa reboot:

```bash
for p in 4 5 6 12 13 16 17 18 19 20 21 22 23 24 25 26 27; do
  sudo dtoverlay w1-gpio gpiopin=$p
done
sudo modprobe w1-therm
```

> [!TIP]
> Perhatikan perbedaan penulisan pemisah parameter:
> - Di dalam file **`config.txt`** -> gunakan **koma (`,`)**: `dtoverlay=w1-gpio,gpiopin=17`
> - Di perintah terminal **`sudo dtoverlay`** -> gunakan **spasi (` `)**: `sudo dtoverlay w1-gpio gpiopin=17`
>
> *(Konfigurasi Cara C bersifat sementara dan hilang saat reboot. Gunakan **Cara A** atau **Cara B** untuk permanen).*

### Catatan Penting Mode Multi-Port "Tinggal Colok"

1. **Posisi Resistor Pull-Up `4.7 kΩ`:**
   Agar benar-benar tinggal pindah colok tanpa merangkai ulang resistor di breadboard, gunakan **modul breakout DS18B20 (KY-001)** yang sudah memiliki resistor `4.7 kΩ` bawaan, **atau** pasang resistor `4.7 kΩ` langsung menempel di konektor kabel sensor antara kabel **`VDD` (Merah / `3.3V`)** dan **`DATA` (Kuning)**.
2. **Penanganan Port Kosong (Anti-*Ghost Device* `00-xxxx` & Hemat CPU):**
   Overlay standar `w1-gpio` kernel mematikan pull-up internal SoC (`brcm,pull = <0>`). Port aktif yang dibiarkan kosong (*floating*) dapat terbaca sebagai sinyal `LOW` palsu dan memunculkan *ghost device* `00-xxxxxxxxxxxx`.
   - Script `ds18b20_thingsboard.py` (`AUTO_PULL_UP_IDLE_PORTS = True`) **secara otomatis** menyalakan *internal pull-up* (`~50 kΩ`) pada semua port 1-Wire aktif melalui `pinctrl` (Bookworm) atau `raspi-gpio` (Bullseye) saat dijalankan, sehingga port yang belum dicolok tetap stabil `HIGH` tanpa *ghost device* dan beban CPU tetap sangat ringan.
   - Jika ingin menonaktifkan salah satu port karena hendak dipakai perangkat lain (mis. relay/LED/PWM), hapus/komentari baris `dtoverlay=w1-gpio,gpiopin=<nomor>` terkait di `config.txt` (dan hapus dari list `W1_GPIO_PINS`).
3. **Deteksi Pindah Port Instan (`~1 Detik` — Tanpa Menunggu TTL 100 Detik Kernel):**
   Secara default kernel Linux 1-Wire memindai bus tiap `10 detik` dan menahan ID sensor di port lama selama `10 × 10s = 100 detik`. Dengan `FAST_HOTPLUG_SCAN = True`, script otomatis melepas kunci ID dari port lama (`w1_master_remove`) dan membangunkan seluruh port (`w1_master_search`) seketika saat sensor dicabut/dipindah, sehingga suhu di port baru langsung terbaca dalam **`~1–1.5 detik`**.

### Verifikasi Pin 1-Wire dan Sensor Terbaca di Linux

Setelah mengaktifkan **Cara A / B** (dan reboot) atau **Cara C**, lakukan 3 langkah verifikasi berikut di terminal Raspberry Pi 4:

1. **Pastikan kernel mengaktifkan 1-Wire di `GPIO 17` (BUKAN di `GPIO 4`):**

   ```bash
   sudo cat /sys/kernel/debug/gpio | grep -iE "w1|onewire"
   ```

   Output yang benar akan menunjukkan `gpio-17` (bukan `gpio-4`):

   ```text
    gpio-17 (GPIO17              |onewire@11          ) out lo
   ```

2. **Pastikan ID unik sensor DS18B20 terdeteksi di bus 1-Wire:**

   ```bash
   ls -l /sys/bus/w1/devices/
   ```

   - **Jika berhasil**, akan muncul folder berawalan **`28-`** diikuti 12 karakter heksadesimal unik (contoh: `28-01204f8a9b1c`), bersama `w1_bus_master1`.

3. **Uji baca nilai suhu mentah dari kernel:**

   ```bash
   cat /sys/bus/w1/devices/28-*/w1_slave
   ```

   Contoh output normal:

   ```text
   73 01 4b 46 7f ff 0d 10 41 : crc=41 YES
   73 01 4b 46 7f ff 0d 10 41 t=28375
   ```

   - `crc=41 YES` menandakan komunikasi data 1-Wire di GPIO 17 valid dan bebas gangguan sinyal.
   - `t=28375` berarti suhu terukur adalah `28375 / 1000` = **`28.375 °C`**.

---

## Panduan Lengkap Setup ThingsBoard

Bagian ini menjabarkan langkah demi langkah menyiapkan ThingsBoard dari nol hingga dashboard pemantauan suhu real-time tampil di layar.

### 1. Menyiapkan Server atau Akun ThingsBoard

Proyek ini secara default sudah dikonfigurasi menggunakan server **ThingsBoard Cloud Europe (EU)**:

- **Opsi 1 — ThingsBoard Cloud Europe / EU (Default Kode Ini)**:
  - Buat akun atau login di **https://eu.thingsboard.cloud/signup** (Dashboard: **https://eu.thingsboard.cloud**).
  - Endpoint resmi ThingsBoard EU yang sudah dipasang langsung di bagian atas `ds18b20_thingsboard.py`:
    - **`THINGSBOARD_HOST`**: `"mqtt.eu.thingsboard.cloud"` (Port `1883` / TLS `8883`)
    - **`THINGSBOARD_SERVER_URL`**: `"https://eu.thingsboard.cloud"`
- **Opsi 2 — Jika Memakai Server ThingsBoard Lain (Cloud US / Live Demo / Docker Lokal)**:
  - Lihat tabel lengkap pada bagian **[Keterangan Jika Menggunakan Server ThingsBoard Berbeda](#3-keterangan-jika-menggunakan-server-thingsboard-berbeda)** di bawah.
  - Jika ingin menjalankan server ThingsBoard sendiri secara lokal dengan Docker:

  ```bash
  docker run -d \
    --name thingsboard-ce \
    --restart always \
    -p 8080:9090 \
    -p 1883:1883 \
    -v ~/.mytb-data:/data \
    -v ~/.mytb-logs:/var/log/thingsboard \
    thingsboard/tb-postgres
  ```

  - Buka browser ke `http://<IP_SERVER_ANDA>:8080` (Login default: `tenant@thingsboard.org` / `tenant`).
  - Ubah variabel di bagian atas `ds18b20_thingsboard.py` menjadi `THINGSBOARD_HOST = "<IP_SERVER_ANDA>"` dan `THINGSBOARD_SERVER_URL = "http://<IP_SERVER_ANDA>:8080"`.

### 2. Membuat Device Baru di ThingsBoard

1. Masuk ke panel kiri ThingsBoard, klik **Entities** -> **Devices**.
2. Klik tombol **`+` (Add Device)** di pojok kanan atas -> pilih **Add new device**.
3. Isi formulir pembuatan perangkat:
   - **Name**: `RPi4-DS18B20-GPIO17`
   - **Device profile**: biarkan `default`
   - **Label** *(opsional)*: `Sensor Suhu Ruang Server`
4. Klik **Add** (atau **Next: Credentials** bila ingin membuat token kustom, atau klik **Add** agar ThingsBoard membuatkan token acak secara otomatis).

### 3. Menyalin Access Token Device

1. Pada daftar **Devices**, klik baris **`RPi4-DS18B20-GPIO17`** yang baru saja dibuat untuk membuka panel detail di sisi kanan.
2. Klik tombol **Copy access token** (atau klik **Manage credentials**, pastikan *Credentials type* adalah **Access token**, lalu salin nilai tokennya).
3. Simpan token tersebut — token ini langsung dimasukkan ke variabel **`THINGSBOARD_TOKEN`** di bagian paling atas file `ds18b20_thingsboard.py`.

### 4. Verifikasi Data Masuk di Latest Telemetry

Setelah script Python dijalankan di Thonny (lihat bagian [Menjalankan Kode di Thonny IDE](#menjalankan-kode-di-thonny-ide-tanpa-file-env) di bawah), script akan mengirimkan payload JSON berikut ke ThingsBoard:

```json
{
  "temperature_c": 28.38,
  "temperature_f": 83.08,
  "sensor_id": "28-01204f8a9b1c",
  "active_sensor_count": 1,
  "gpio_pin": 18,
  "temperature_c_gpio18": 28.38,
  "sensor_id_gpio18": "28-01204f8a9b1c"
}
```

*(Jika Anda mencolok beberapa sensor DS18B20 sekaligus di port berbeda — misalnya di `GPIO 17` dan `GPIO 18` — semuanya otomatis dikirim bersamaan dalam `temperature_c_gpio17`, `temperature_c_gpio18`, dst.)*

Untuk memastikan data sudah masuk ke ThingsBoard:

1. Buka kembali **Entities** -> **Devices** -> klik **`RPi4-DS18B20-GPIO17`**.
2. Buka tab **Latest telemetry**.
3. Anda akan melihat 4 *key* muncul dan diperbarui setiap beberapa detik:
   - `temperature_c` (Suhu dalam Celcius)
   - `temperature_f` (Suhu dalam Fahrenheit)
   - `sensor_id` (ID ROM 1-Wire unik sensor DS18B20)
   - `gpio_pin` (`17`)

### 5. Membuat Dashboard Grafik dan Gauge Real-Time

Cara cepat membuat Dashboard langsung dari tab **Latest telemetry**:

1. Di dalam tab **Latest telemetry** pada device `RPi4-DS18B20-GPIO17`:
   - Centang kotak di sebelah kiri key **`temperature_c`**.
   - Klik tombol **Show on widget** yang muncul di bagian atas tabel.
2. **Menambahkan Widget Gauge (Indikator Jarum / Angka Suhu)**:
   - Pada *Current bundle*, pilih ** Analogue gauges** atau **Radial gauge** (atau **Cards** -> **Value card**).
   - Klik **Add to dashboard**.
   - Pilih **Create new dashboard**, ketik judul **`Monitoring Suhu RPi4 DS18B20`**, centang **Open dashboard**, lalu klik **Add**.
3. **Menambahkan Widget Grafik Riwayat Suhu (Time-Series Chart)**:
   - Di dalam dashboard yang terbuka, klik tombol **Edit mode** (ikon pensil di kanan atas).
   - Klik **`+ Add new widget`** -> pilih kategori **Charts** -> pilih **Time series chart**.
   - Pada bagian **Datasources**:
     - Pilih *Device* -> **`RPi4-DS18B20-GPIO17`**.
     - Pada *Series*, pilih key **`temperature_c`**, ubah label menjadi `Suhu (°C)` dan satuan (*Units*) menjadi `°C`.
   - Klik **Add**.
4. **Mengatur Jendela Waktu Real-Time**:
   - Klik pengaturan **Timewindow** (ikon jam di atas dashboard), pilih **Real-time** -> **Last 15 minutes** (atau **Last 1 hour**), lalu klik **Update**.
   - Klik tombol **Save** (centang/simpan di kanan atas) untuk menyimpan tata letak dashboard.

### 6. Opsional Membuat Alarm Suhu Tinggi

Jika Anda ingin ThingsBoard memunculkan alarm otomatis ketika suhu melampaui batas tertentu (misal `> 35 °C`):

1. Buka menu **Profiles** -> **Device profiles** -> klik profil **`default`** (atau buat Device Profile khusus misal `Temperature-Sensor-Profile` dan arahkan device ke profil ini).
2. Masuk ke mode Edit -> buka tab **Alarm rules** -> klik **Add alarm rule**.
3. Isi **Alarm type**: `High Temperature`.
4. Di bawah **Create alarm rules**:
   - **Severity**: `Critical`
   - Klik **Add alarm condition** -> klik **Add key filter**:
     - **Key type**: `Time series`
     - **Key name**: `temperature_c`
     - **Value type**: `Numeric`
     - **Operation**: `Greater than` -> masukkan nilai `35`
5. Di bawah **Clear alarm rules** *(opsional agar alarm hilang otomatis saat suhu turun)*:
   - Tambahkan kondisi `temperature_c` -> `Less than or equal` -> `33`.
6. Klik **Apply changes**. Anda kemudian dapat menambahkan widget **Alarm widgets -> Alarms table** ke Dashboard Anda.

---

## Menjalankan Kode di Thonny IDE (Tanpa File .env)

Proyek ini dirancang sederhana untuk keperluan belajar — **tidak memerlukan file `.env`**. Seluruh konfigurasi ThingsBoard dan sensor langsung ditulis pada variabel di bagian paling atas file [`ds18b20_thingsboard.py`](./ds18b20_thingsboard.py) dan siap dijalankan lewat **Thonny Python IDE** di Raspberry Pi 4.

### 1. Paket paho-mqtt Otomatis Terinstal (Tanpa Install Manual)

Anda **tidak wajib** menginstal `paho-mqtt` secara manual lagi:
- Saat klik tombol **Run (`▶`)** pertama kali, script otomatis menginstal `paho-mqtt` ke folder lokal `./.vendor` (`pip install --target ./.vendor paho-mqtt` — **tanpa `sudo`** dan **100% aman dari error PEP 668 `externally-managed-environment`** di Raspberry Pi OS Bookworm).
- Jika modul `pip` belum tersedia di OS Lite, script mencoba fallback otomatis `sudo -n apt-get install -y python3-paho-mqtt`.
- Jika Raspberry Pi sedang berada di jaringan LAN tertutup tanpa akses internet ke PyPI/APT, script otomatis beralih memakai protokol **HTTP/HTTPS** (`urllib.request` bawaan Python) sehingga pengiriman ke ThingsBoard tetap berjalan.
- *(Opsional jika tetap ingin menginstal manual lebih dulu di sistem: `sudo apt update && sudo apt install -y python3-paho-mqtt`)*.

### 2. Edit Variabel ThingsBoard Langsung di Atas Kode

1. Buka file [`ds18b20_thingsboard.py`](./ds18b20_thingsboard.py) di **Thonny** (*File -> Open...*).
2. Lihat bagian paling atas kode — ganti **`THINGSBOARD_TOKEN`** dengan Access Token dari device ThingsBoard Anda, serta isi **`SUDO_PASSWORD`** dengan password login Raspberry Pi Anda jika `sudo` di OS Anda meminta password (agar auto-aktivasi `dtoverlay` 17 port berjalan otomatis tanpa gagal `sudo: a password is required`):

```python
THINGSBOARD_HOST = "mqtt.eu.thingsboard.cloud"               # Host MQTT ThingsBoard (Default: Server EU)
THINGSBOARD_SERVER_URL = "https://eu.thingsboard.cloud"      # URL Server ThingsBoard (Default: Server EU)
THINGSBOARD_TOKEN = "MASUKKAN_ACCESS_TOKEN_DEVICE_ANDA"      # <-- WAJIB GANTI DI SINI
SUDO_PASSWORD = ""                                           # <-- Isi password login Raspberry Pi jika sudo butuh password
THINGSBOARD_PROTOCOL = "mqtt"                                # Pilihan protokol: "mqtt" (default) atau "http"
THINGSBOARD_MQTT_PORT = 1883                                 # Port MQTT: 1883 (standar) atau 8883 (jika TLS=True)
THINGSBOARD_USE_TLS = False                                  # Ubah ke True jika memakai MQTTS port 8883
THINGSBOARD_MQTT_TOPIC = "v1/devices/me/telemetry"
THINGSBOARD_HTTP_TIMEOUT = 10

# Konfigurasi Sensor Suhu DS18B20 (Mode Multi-Port Tinggal Colok & Auto-Overlay)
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

# Mode Belajar / Uji Coba di Thonny
SIMULATE_MODE = False                                        # True = kirim suhu simulasi tanpa sensor fisik
DRY_RUN_MODE = False                                         # True = tes baca sensor di Shell Thonny tanpa ThingsBoard
```

> [!CAUTION]
> **Keamanan Kredensial:** Jangan meng-commit atau meng-upload file `ds18b20_thingsboard.py` ke repositori publik (GitHub) dalam keadaan `THINGSBOARD_TOKEN` atau `SUDO_PASSWORD` berisi password/token asli Anda. Untuk pemakaian via terminal/service, Anda juga bisa mengosongkan `SUDO_PASSWORD = ""` di kode dan memakai environment variable `RPI_SUDO_PASSWORD`.

### 3. Keterangan Jika Menggunakan Server ThingsBoard Berbeda

Secara default, kode menggunakan **ThingsBoard Cloud Region Europe (EU)**. Jika akun ThingsBoard Anda dibuat di server/region yang berbeda, sesuaikan variabel **`THINGSBOARD_HOST`** dan **`THINGSBOARD_SERVER_URL`** di bagian atas kode sesuai tabel berikut:

| Server ThingsBoard yang Digunakan | Nilai `THINGSBOARD_HOST` (MQTT) | Nilai `THINGSBOARD_SERVER_URL` (Web / HTTP) | Keterangan Tambahan |
| :--- | :--- | :--- | :--- |
| **ThingsBoard Cloud Europe / EU** *(Default)* | `"mqtt.eu.thingsboard.cloud"` *(atau `"eu.thingsboard.cloud"`)* | `"https://eu.thingsboard.cloud"` | Gunakan ini jika Anda login di `eu.thingsboard.cloud` |
| **ThingsBoard Cloud US / North America** | `"mqtt.thingsboard.cloud"` *(atau `"thingsboard.cloud"`)* | `"https://thingsboard.cloud"` | Gunakan ini jika URL dashboard Anda `thingsboard.cloud` (tanpa `eu.`) |
| **ThingsBoard Live Demo** | `"demo.thingsboard.io"` | `"https://demo.thingsboard.io"` | Jika port MQTT `1883` di server demo tertutup, ubah `THINGSBOARD_PROTOCOL = "http"` |
| **ThingsBoard Lokal / Self-Hosted** *(Docker / Server Kampus)* | `"192.168.1.100"` *(ganti IP server)* | `"http://192.168.1.100:8080"` *(ganti IP & port)* | Pastikan RPi 4 berada di jaringan LAN/Wi-Fi yang sama dengan server |

> [!WARNING]
> **Pastikan Server Sesuai Lokasi Akun Anda!**
> Device dan Access Token yang dibuat di **ThingsBoard EU (`eu.thingsboard.cloud`)** tidak terdaftar di server **US (`thingsboard.cloud`)** maupun **Demo (`demo.thingsboard.io`)**, begitu pula sebaliknya. Jika salah server, akan muncul pesan gagal autentikasi MQTT (`reason_code=4` atau `5` / *Not authorized*).

### 4. Klik Run di Thonny dan Mode Belajar

1. Simpan file di Thonny (`Ctrl + S`).
2. Klik tombol hijau **Run (`▶`)** di toolbar atas Thonny (atau tekan tombol **`F5`**).
3. Lihat panel **Shell** di bagian bawah Thonny — pembacaan suhu akan tampil setiap `5` detik:
   ```text
   2026-12-15 21:15:00 [INFO] Memulai pembaca DS18x20 | GPIO BCM=17 (Non-GPIO 4) | Protokol=MQTT | Interval=5.0s
   2026-12-15 21:15:00 [INFO] Sensor DS18x20 terdeteksi di bus 1-Wire: 28-01204f8a9b1c
   2026-12-15 21:15:01 [INFO] Terhubung ke ThingsBoard MQTT (mqtt.eu.thingsboard.cloud:1883)
   2026-12-15 21:15:01 [INFO] Sensor=28-01204f8a9b1c | GPIO=17 | Suhu=28.38 °C (83.08 °F) -> ThingsBoard (mqtt.eu.thingsboard.cloud)
   ```
4. Untuk menghentikan program, klik tombol merah **Stop (`■`)** di Thonny atau tekan `Ctrl + C` di panel Shell.

> [!TIP]
> **Tips Belajar Bertahap di Thonny:**
> - **Ingin mengetes rangkaian sensor DS18B20 dulu sebelum membuat akun ThingsBoard?** Ubah `DRY_RUN_MODE = True` di atas kode lalu klik **Run (`▶`)**. Suhu akan tampil di Shell Thonny tanpa terhubung ke internet.
> - **Ingin mengetes dashboard ThingsBoard dulu sebelum merangkai sensor fisik?** Ubah `SIMULATE_MODE = True` di atas kode (dengan `THINGSBOARD_TOKEN` sudah terisi) lalu klik **Run (`▶`)**.

### Opsional: Menjalankan Lewat Terminal atau Otomatis Saat Boot

Selain lewat Thonny, file `ds18b20_thingsboard.py` juga tetap bisa dijalankan langsung dari terminal Raspberry Pi 4:

```bash
python3 ds18b20_thingsboard.py
```

Jika suatu saat ingin menjalankannya otomatis di latar belakang saat Raspberry Pi 4 menyala (`systemd`), buat service `/etc/systemd/system/ds18b20-thingsboard.service`:

```ini
[Unit]
Description=DS18B20 (GPIO 17) Telemetry Publisher to ThingsBoard
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/rpi4-ds18b20-thingsboard
ExecStart=/usr/bin/python3 /home/pi/rpi4-ds18b20-thingsboard/ds18b20_thingsboard.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Lalu aktifkan dengan `sudo systemctl daemon-reload && sudo systemctl enable --now ds18b20-thingsboard.service`.

---

## Troubleshooting Masalah Umum

| Gejala / Pesan Error | Penyebab Umum | Solusi Perbaikan |
| :--- | :--- | :--- |
| Sudah aktifkan 1-Wire di `raspi-config`, tapi sensor di GPIO 17 tetap tidak terbaca | `raspi-config` hanya menulis `dtoverlay=w1-gpio` (terkunci ke **GPIO 4 default**) | Ubah baris tersebut menjadi **`dtoverlay=w1-gpio,gpiopin=17`** di `/boot/firmware/config.txt` lalu `sudo reboot` |
| Folder `/sys/bus/w1/devices/` tidak ada | Overlay `w1-gpio` belum dimuat kernel atau salah mengedit `/boot/config.txt` di OS Bookworm | Edit **`/boot/firmware/config.txt`**, tambahkan `dtoverlay=w1-gpio,gpiopin=17` lalu reboot, atau jalankan `sudo dtoverlay w1-gpio gpiopin=17` |
| Tidak ada folder `28-xxxx`, malah muncul `00-800000000000` yang berubah-ubah | Resistor pull-up `4.7 kΩ` belum terpasang atau longgar, atau salah colok pin GPIO | Pastikan resistor `4.7 kΩ` terhubung kuat antara `3.3V` (Pin 1) dan `GPIO 17` (Pin 11), serta kabel DATA benar di **Pin Fisik 11** |
| Sensor terasa sangat panas saat disentuh | Kaki `VDD` dan `GND` terbalik pada kemasan TO-92 | **Segera cabut daya!** Cek kembali orientasi sisi datar sensor DS18B20: Kiri = `GND`, Tengah = `DQ`, Kanan = `VDD (3.3V)` |
| Nilai suhu terbaca `85.0 °C` terus-menerus | Tegangan `VDD` sensor drop / kabel VCC putus sehingga masuk *parasitic power* tidak stabil | Cek sambungan kabel Merah dari `Pin 1 (3.3V)` ke kaki `VDD` sensor |
| Error `Gagal autentikasi/koneksi MQTT (reason_code=4 atau 5)` | `THINGSBOARD_TOKEN` salah atau server di kode berbeda dengan tempat akun dibuat (mis. EU vs US vs Demo) | Cek URL dashboard ThingsBoard Anda lalu sesuaikan `THINGSBOARD_HOST` & `THINGSBOARD_TOKEN` di bagian atas `ds18b20_thingsboard.py` |
| Muncul peringatan `Sebagian port gagal diaktifkan otomatis (...): sudo: a password is required` | Akun Raspberry Pi OS membutuhkan password untuk perintah `sudo dtoverlay` | Isi variabel **`SUDO_PASSWORD = "password_rpi_anda"`** di bagian paling atas `ds18b20_thingsboard.py` (di bawah `THINGSBOARD_TOKEN`), lalu klik **Run (`▶`)** lagi |
| Muncul pesan `Auto-install 'paho-mqtt' tidak berhasil -> Otomatis beralih ke protokol HTTP/HTTPS` | Raspberry Pi tidak memiliki akses internet ke PyPI/APT saat pertama kali dijalankan | Data **tetap terkirim** lewat HTTP/HTTPS; jika butuh MQTT di jaringan offline, instal sekali saat ada internet: `sudo apt install -y python3-paho-mqtt` |
| Koneksi MQTT *timeout* padahal internet aktif | Jaringan Wi-Fi kampus/sekolah memblokir port TCP `1883` | Ubah `THINGSBOARD_PROTOCOL = "http"` di bagian atas `ds18b20_thingsboard.py` (otomatis memakai HTTPS port `443`) |

---

## Struktur Direktori Proyek

```text
rpi4-ds18b20-thingsboard/
├── ds18b20_thingsboard.py   # Script Python siap jalankan di Thonny (variabel langsung di atas kode)
├── wiring_diagram.svg       # Gambar skema visual wiring RPi 4 + DS18B20 di GPIO 17 (Pin 11)
├── requirements.txt         # Daftar paket Python (paho-mqtt)
├── .gitignore               # Daftar file cache Python yang diabaikan Git
└── README.md                # Dokumentasi lengkap 1-Wire non-GPIO4, Thonny, dan ThingsBoard
```
