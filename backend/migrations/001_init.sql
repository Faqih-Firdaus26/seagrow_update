-- SeaGrow — schema awal (sesuai backend/models.py)
--
-- Jalankan:
--   mysql -u root -p < backend/migrations/001_init.sql
--
-- User default (admin/admin123, operator/operator123) tidak di-seed di sini —
-- app.py membuatnya otomatis saat startup kalau tabel users masih kosong.

CREATE DATABASE IF NOT EXISTS seagrow
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE seagrow;

CREATE TABLE IF NOT EXISTS users (
  id            INT AUTO_INCREMENT PRIMARY KEY,
  username      VARCHAR(80)  NOT NULL,
  password_hash VARCHAR(256) NOT NULL,
  role          VARCHAR(20)  NOT NULL DEFAULT 'operator',
  created_at    DATETIME     NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_users_username (username),
  KEY ix_users_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS sensor_readings (
  id          INT AUTO_INCREMENT PRIMARY KEY,
  device_id   VARCHAR(50) NOT NULL DEFAULT 'SEAGROW-T001',
  message_id  INT         NULL,
  ph          FLOAT       NULL,
  salinity    FLOAT       NULL,
  temp_c      FLOAT       NULL,
  temp_f      FLOAT       NULL,
  voltage_ph  FLOAT       NULL,
  voltage_sal FLOAT       NULL,
  rssi        INT         NULL,
  error_count INT         NULL DEFAULT 0,
  lora_status VARCHAR(20) NULL DEFAULT 'online',
  status      VARCHAR(20) NULL DEFAULT 'online',
  timestamp   DATETIME    NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_sensor_readings_device_id (device_id),
  KEY ix_sensor_readings_timestamp (timestamp)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS control_logs (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  device_id    VARCHAR(50) NOT NULL DEFAULT 'SEAGROW-T001',
  action       VARCHAR(20) NOT NULL,
  duration_sec INT         NULL DEFAULT 0,
  mode         VARCHAR(20) NULL DEFAULT 'manual',
  triggered_by VARCHAR(50) NULL DEFAULT 'manual',
  status       VARCHAR(20) NULL DEFAULT 'pending',
  timestamp    DATETIME    NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
