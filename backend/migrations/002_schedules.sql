-- SeaGrow — tabel jadwal penyemaian (halaman "Input Jadwal")
--
-- Jalankan:
--   mysql -u root -h 127.0.0.1 < backend/migrations/002_schedules.sql
--
-- Hanya ada satu jadwal aktif; POST /api/schedule menimpa yang lama.

USE seagrow;

CREATE TABLE IF NOT EXISTS schedules (
  id         INT AUTO_INCREMENT PRIMARY KEY,
  start_date DATE     NOT NULL,
  created_at DATETIME NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
