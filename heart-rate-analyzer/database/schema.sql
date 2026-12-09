CREATE DATABASE IF NOT EXISTS `heart_rate_db`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `heart_rate_db`;

CREATE TABLE IF NOT EXISTS `datasets` (
  `id` INT AUTO_INCREMENT PRIMARY KEY,
  `source_name` VARCHAR(255) NOT NULL,
  `method` VARCHAR(50) NOT NULL,
  `threshold_val` DOUBLE NOT NULL,
  `row_count` INT NOT NULL,
  `avg_bpm` DOUBLE NOT NULL,
  `max_bpm` DOUBLE NOT NULL,
  `min_bpm` DOUBLE NOT NULL,
  `max_derivative` DOUBLE NULL,
  `min_derivative` DOUBLE NULL,
  `largest_change` DOUBLE NULL,
  `largest_change_time` DOUBLE NULL,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS `heart_rate_records` (
  `id` BIGINT AUTO_INCREMENT PRIMARY KEY,
  `dataset_id` INT NOT NULL,
  `waktu` DOUBLE NOT NULL,
  `bpm` DOUBLE NOT NULL,
  `turunan` DOUBLE NULL,
  `kondisi` VARCHAR(30) NOT NULL,
  INDEX `idx_dataset_waktu` (`dataset_id`, `waktu`),
  CONSTRAINT `fk_records_dataset`
    FOREIGN KEY (`dataset_id`) REFERENCES `datasets` (`id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
