# Raspberry Pi 4 + Sensor Suhu DS18B20 (Selain GPIO 4) + ThingsBoard IoT

Proyek Python siap pakai untuk membaca sensor suhu digital **DS18B20** (serta keluarga DS18 lainnya: `DS18S20`, `DS1822`, `DS1825`) pada **Raspberry Pi 4** menggunakan jalur **1-Wire pada pin selain GPIO 4** (default proyek ini: **GPIO 17 / Pin Fisik 11**), kemudian mengirimkan data telemetri suhu secara real-time ke platform IoT **ThingsBoard** melalui protokol **MQTT** atau **HTTP REST API**.

> [!IMPORTANT]
> ### WAJIB SETUP 1-WIRE KHUSUS (SELAIN GPIO 4 DEFAULT)!
> Sensor DS18B20 **100% WAJIB** menggunakan driver kernel **1-Wire (`w1-gpio` & `w1-therm`)**.
> **JANGAN hanya mengaktifkan 1-Wire lewat `sudo raspi-config`**, karena `raspi-config` secara default mengunci 1-Wire ke **GPIO 4 (Pin Fisik 7)**.
>
> **Cara Cepat Mengaktifkan 1-Wire di Pin Selain GPIO 4 (Contoh Default Proyek: `GPIO 17` / Pin Fisik 11):**
>
> 1. **Hardware Wajib:** Pasang resistor pull-up **`4.7 kΩ`** di antara **`3.3V` (Pin Fisik 1)** dan **`GPIO 17` (Pin Fisik 11)**.
> 2. **Setup Permanen (`config.txt`):** Buka `/boot/firmware/config.txt` *(OS Bookworm)* atau `/boot/config.txt` *(OS Bullseye)*, lalu pastikan baris `dtoverlay` ditulis dengan parameter **`gpiopin=`**:
>    ```diff
>    - dtoverlay=w1-gpio
>    + dtoverlay=w1-gpio,gpiopin=17
>    ```
>    *(Simpan lalu jalankan `sudo reboot`. Ganti angka `17` dengan nomor **BCM GPIO** lain jika memakai pin selain GPIO 17).*
> 3. **Atau Tes Langsung Tanpa Reboot:**
>    ```bash
>    sudo dtoverlay w1-gpio gpiopin=17 && sudo modprobe w1-therm
>    ```
>
> Panduan detail langkah demi langkah tersedia di bagian **[WAJIB: Cara Setup 1-Wire Selain GPIO 4 Default](#wajib-cara-setup-1-wire-selain-gpio-4-default)**.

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

Proyek ini menggunakan **GPIO 17 (Pin Fisik 11)** sebagai standar, namun Anda bebas menggantinya ke pin GPIO digital bebas lainnya sesuai tabel berikut:

> [!CAUTION]
> Parameter `gpiopin=` **WAJIB diisi nomor GPIO BCM**, **BUKAN nomor urutan Pin Fisik di papan!**
> Contoh: Untuk **Pin Fisik 11**, tulis **`gpiopin=17`** (karena Pin Fisik 11 adalah **BCM GPIO 17**). Jangan menulis `gpiopin=11` karena `11` adalah BCM GPIO 11 (jalur SPI SCLK di Pin Fisik 23).

| Pin BCM (Gunakan di `gpiopin=`) | Pin Fisik Header RPi 4 | Status untuk 1-Wire DS18B20 |
| :--- | :--- | :--- |
| **GPIO 17** *(Default Proyek)* | **Pin 11** | **Direkomendasikan** — bebas fungsi khusus default |
| **GPIO 27** | **Pin 13** | **Direkomendasikan** — bebas fungsi khusus default |
| **GPIO 22** | **Pin 15** | **Direkomendasikan** — bebas fungsi khusus default |
| **GPIO 5 / 6 / 13 / 19 / 26** | Pin 29 / 31 / 33 / 35 / 37 | Aman digunakan jika tidak dipakai proyek lain |
| GPIO 4 | Pin 7 | Sengaja **dihindari** sesuai kebutuhan proyek ini |
| GPIO 2 & GPIO 3 (SDA/SCL) | Pin 3 & Pin 5 | **Hindari** — memiliki resistor pull-up permanen `1.8 kΩ` di PCB RPi 4 untuk I2C |
| GPIO 14 & GPIO 15 (TX/RX) | Pin 8 & Pin 10 | **Hindari** — bentrok dengan komunikasi Serial/UART console |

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

3. **Cek apakah pernah mengaktifkan 1-Wire lewat `raspi-config`, lalu atur `gpiopin=17`:**
   - Jika di dalam file **sudah ada** baris `dtoverlay=w1-gpio` (bekas `raspi-config`), **UBAH** baris tersebut (atau beri tanda komentar `#`) agar **GPIO 4 benar-benar dilepas** dan tidak bentrok:

     ```diff
     - dtoverlay=w1-gpio
     + dtoverlay=w1-gpio,gpiopin=17
     ```

   - Jika **belum ada** sama sekali, gulir ke baris paling bawah (di bawah blok `[all]`) lalu tambahkan:

     ```ini
     # WAJIB: Aktifkan 1-Wire pada GPIO 17 (Pin Fisik 11) - SELAIN GPIO 4 DEFAULT
     dtoverlay=w1-gpio,gpiopin=17
     ```

4. **Simpan perubahan dan Reboot Raspberry Pi 4:**
   Tekan `Ctrl + O` -> `Enter` untuk menyimpan, tekan `Ctrl + X` untuk keluar dari `nano`, lalu jalankan:

   ```bash
   sudo reboot
   ```

### Cara B: Setup Cepat Satu Baris Perintah (One-Liner)

Jika ingin mengonfigurasi `config.txt` secara otomatis lewat terminal SSH tanpa mengedit manual (otomatis mendeteksi Bookworm `/boot/firmware/config.txt` maupun Bullseye `/boot/config.txt`, serta mengganti `dtoverlay=w1-gpio` default menjadi `gpiopin=17`):

```bash
CFG="/boot/firmware/config.txt"; [ ! -f "$CFG" ] && CFG="/boot/config.txt"
sudo sed -i 's/^dtoverlay=w1-gpio$/#dtoverlay=w1-gpio (dinonaktifkan agar bebas dari GPIO 4)/' "$CFG"
grep -q '^dtoverlay=w1-gpio,gpiopin=17' "$CFG" || echo 'dtoverlay=w1-gpio,gpiopin=17' | sudo tee -a "$CFG"
tail -n 5 "$CFG"
```

Setelah memastikan baris `dtoverlay=w1-gpio,gpiopin=17` tampil di output terakhir, jalankan:

```bash
sudo reboot
```

### Cara C: Aktifkan Langsung Tanpa Reboot (Sementara)

Jika Anda tidak ingin me-reboot Raspberry Pi 4 sekarang, muat overlay `w1-gpio` pada **GPIO 17** secara dinamis di *runtime*:

```bash
sudo dtoverlay w1-gpio gpiopin=17
sudo modprobe w1-therm
```

> [!TIP]
> Perhatikan perbedaan penulisan pemisah parameter:
> - Di dalam file **`config.txt`** -> gunakan **koma (`,`)**: `dtoverlay=w1-gpio,gpiopin=17`
> - Di perintah terminal **`sudo dtoverlay`** -> gunakan **spasi (` `)**: `sudo dtoverlay w1-gpio gpiopin=17`
>
> *(Konfigurasi Cara C bersifat sementara dan akan hilang saat reboot. Tetap terapkan **Cara A** atau **Cara B** untuk penggunaan permanen).*

### Cara Mengganti ke Pin GPIO Lain (Misal GPIO 27 atau GPIO 22)

Apabila **GPIO 17** juga sedang terpakai di Raspberry Pi 4 Anda dan Anda ingin memakai pin selain GPIO 4 lainnya (misalnya **GPIO 27 / Pin Fisik 13** atau **GPIO 22 / Pin Fisik 15**), cukup sesuaikan **3 titik** berikut agar sinkron:

1. **Kabel Fisik & Resistor Pull-Up `4.7 kΩ`**: Pindahkan kabel `DATA` sensor DS18B20 beserta kaki resistor pull-up `4.7 kΩ` (dari `3.3V`) ke pin fisik yang baru (misal Pin Fisik 13 untuk `GPIO 27`).
2. **Parameter `gpiopin=` di `config.txt`** (atau perintah `sudo dtoverlay`):
   ```ini
   dtoverlay=w1-gpio,gpiopin=27
   ```
3. **Variabel `W1_GPIO_PIN` di bagian paling atas kode `ds18b20_thingsboard.py`**:
   ```python
   W1_GPIO_PIN = 27
   ```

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
  "gpio_pin": 17
}
```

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

### 1. Instal Paket paho-mqtt untuk Thonny

Pilih **salah satu** cara paling mudah berikut di Raspberry Pi 4:

- **Cara Lewat Terminal Raspberry Pi (Paling Cepat untuk Thonny Bawaan OS):**
  ```bash
  sudo apt update
  sudo apt install -y python3-paho-mqtt
  ```
- **Atau Langsung dari Menu Dalam Thonny IDE:**
  1. Buka aplikasi **Thonny** (*Menu Raspberry -> Programming -> Thonny*).
  2. Klik menu atas **Tools** -> **Manage packages...**
  3. Ketik **`paho-mqtt`** di kotak pencarian -> klik **Search on PyPI** -> klik **Install**.

### 2. Edit Variabel ThingsBoard Langsung di Atas Kode

1. Buka file [`ds18b20_thingsboard.py`](./ds18b20_thingsboard.py) di **Thonny** (*File -> Open...*).
2. Lihat bagian paling atas kode — ganti **`THINGSBOARD_TOKEN`** dengan Access Token dari device ThingsBoard Anda:

```python
THINGSBOARD_HOST = "mqtt.eu.thingsboard.cloud"               # Host MQTT ThingsBoard (Default: Server EU)
THINGSBOARD_SERVER_URL = "https://eu.thingsboard.cloud"      # URL Server ThingsBoard (Default: Server EU)
THINGSBOARD_TOKEN = "MASUKKAN_ACCESS_TOKEN_DEVICE_ANDA"      # <-- WAJIB GANTI DI SINI
THINGSBOARD_PROTOCOL = "mqtt"                                # Pilihan protokol: "mqtt" (default) atau "http"
THINGSBOARD_MQTT_PORT = 1883                                 # Port MQTT: 1883 (standar) atau 8883 (jika TLS=True)
THINGSBOARD_USE_TLS = False                                  # Ubah ke True jika memakai MQTTS port 8883
THINGSBOARD_MQTT_TOPIC = "v1/devices/me/telemetry"
THINGSBOARD_HTTP_TIMEOUT = 10

# Konfigurasi Sensor Suhu DS18B20 (1-Wire pada Pin Selain GPIO 4)
W1_GPIO_PIN = 17                                             # Nomor BCM GPIO selain 4 (17 = Pin Fisik 11)
DS18_SENSOR_ID = ""                                          # Kosongkan ("") agar ID sensor 28-xxxx terdeteksi otomatis
READ_INTERVAL = 5.0                                          # Jeda pembacaan & pengiriman suhu (detik)

# Mode Belajar / Uji Coba di Thonny
SIMULATE_MODE = False                                        # True = kirim suhu simulasi tanpa sensor fisik
DRY_RUN_MODE = False                                         # True = tes baca sensor di Shell Thonny tanpa ThingsBoard
```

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
| Error `Paket 'paho-mqtt' belum terinstal` di Thonny | Paket `paho-mqtt` belum terpasang di interpreter Python Thonny | Di Thonny klik **Tools -> Manage packages -> `paho-mqtt` -> Install**, atau jalankan `sudo apt install -y python3-paho-mqtt` |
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
