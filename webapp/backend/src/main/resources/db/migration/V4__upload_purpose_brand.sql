-- Logo thương hiệu (ADM-07) phải là ảnh do Admin upload qua UPL-01 với purpose BRAND (docs/OPEN_QUESTIONS.md #4).
ALTER TABLE uploaded_files DROP CONSTRAINT uploaded_files_purpose_check;
ALTER TABLE uploaded_files ADD CONSTRAINT uploaded_files_purpose_check
  CHECK (purpose IN ('POST','REPORT','AVATAR','COVER','GROUP','MESSAGE','BRAND'));
