-- SeaGrow — siklus budidaya otomatis (penjemuran 10 harian + panen otomatis)
--
-- Jalankan:
--   mysql -u root -h 127.0.0.1 < backend/migrations/003_cycle.sql
--
-- Dua "durasi" yang berbeda dan tidak boleh tertukar:
--   motor_sec    = berapa DETIK stepper berputar (20–30)
--   drying_hours = berapa JAM jaring dijemur di atas air (1–10)

USE seagrow;

-- Setelan siklus menempel pada jadwal yang sedang berjalan.
ALTER TABLE schedules
  ADD COLUMN drying_hours  INT      NOT NULL DEFAULT 5   AFTER start_date,
  ADD COLUMN motor_sec     INT      NOT NULL DEFAULT 25  AFTER drying_hours,
  ADD COLUMN interval_days INT      NOT NULL DEFAULT 10  AFTER motor_sec,
  ADD COLUMN harvested_at  DATETIME NULL                 AFTER interval_days;

-- Riwayat penjemuran. Selain jadi catatan, tabel ini mencegah scheduler
-- mengangkat jaring berkali-kali sepanjang hari ke-10 (anti-dobel).
CREATE TABLE IF NOT EXISTS drying_sessions (
  id           INT AUTO_INCREMENT PRIMARY KEY,
  schedule_id  INT         NOT NULL,
  day_index    INT         NOT NULL,
  drying_hours INT         NOT NULL,
  triggered_by VARCHAR(20) NOT NULL DEFAULT 'auto',
  started_at   DATETIME    NULL DEFAULT CURRENT_TIMESTAMP,
  KEY ix_drying_schedule (schedule_id),
  KEY ix_drying_started  (started_at),
  UNIQUE KEY uq_drying_cycle_day (schedule_id, day_index)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
