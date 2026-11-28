// Thông số của từng ngành hàng, dùng chung cho form đăng bài và trang chi tiết.
// `number` được gửi lên dạng số; ramGb, storageGb, batteryHealth phải là số nguyên (máy chủ kiểm tra).
const COLOR = { key: 'color', label: 'Màu' };
const BATTERY_HEALTH = { key: 'batteryHealth', label: 'Sức khỏe pin (%)', number: true, integer: true, min: 0, max: 100 };
const RAM = { key: 'ramGb', label: 'RAM (GB)', number: true, integer: true, min: 1 };
const SCREEN = { key: 'screenInch', label: 'Màn hình (inch)', number: true, min: 0, step: 0.1 };
const RESOLUTION = { key: 'resolution', label: 'Độ phân giải', hint: 'vd: 1920x1080, Full HD' };
const REFRESH = { key: 'refreshRateHz', label: 'Tần số quét (Hz)', number: true, integer: true, min: 1 };

export const SPEC_FIELDS = {
  laptop: [
    { key: 'cpu', label: 'CPU', hint: 'vd: Core i5-1135G7' },
    RAM,
    { key: 'storageGb', label: 'Dung lượng ổ cứng (GB)', number: true, integer: true, min: 1 },
    { key: 'storageType', label: 'Loại ổ cứng', hint: 'SSD, HDD, eMMC' },
    { key: 'gpu', label: 'Card đồ họa', hint: 'vd: GTX 1650, Iris Xe' },
    SCREEN,
    RESOLUTION,
    REFRESH,
    { key: 'os', label: 'Hệ điều hành' },
    { key: 'weightKg', label: 'Trọng lượng (kg)', number: true, min: 0, step: 0.01 },
    { key: 'ports', label: 'Cổng kết nối', hint: 'vd: USB-C, HDMI, LAN' },
    BATTERY_HEALTH,
    COLOR,
  ],
  'dien-thoai': [
    { key: 'cpu', label: 'Chip xử lý', hint: 'vd: Snapdragon 8 Gen 2, A15' },
    RAM,
    { key: 'storageGb', label: 'Bộ nhớ trong (GB)', number: true, integer: true, min: 1 },
    SCREEN,
    RESOLUTION,
    REFRESH,
    { key: 'camera', label: 'Camera', hint: 'vd: chính 50MP, trước 12MP' },
    { key: 'batteryMah', label: 'Dung lượng pin (mAh)', number: true, integer: true, min: 1 },
    BATTERY_HEALTH,
    { key: 'os', label: 'Hệ điều hành' },
    COLOR,
  ],
  'tai-nghe': [
    { key: 'connectivity', label: 'Kết nối', options: [['wireless', 'Không dây'], ['wired', 'Có dây']] },
    { key: 'noiseCancelling', label: 'Chống ồn', options: [['true', 'Có'], ['false', 'Không']] },
    { key: 'style', label: 'Kiểu đeo', hint: 'chụp tai, nhét tai, đeo cổ' },
    { key: 'batteryHours', label: 'Thời lượng pin (giờ)', number: true, min: 0, step: 0.5 },
    { key: 'microphone', label: 'Micro', hint: 'vd: có, chống ồn đàm thoại' },
    COLOR,
  ],
};

export const SPEC_LABELS = Object.fromEntries(
  Object.values(SPEC_FIELDS).flat().map(({ key, label }) => [key, label]),
);

/** Giá trị form → đối tượng specs gửi lên: bỏ ô trống và ô của ngành hàng khác, giữ khóa lạ đã có sẵn. */
export function readSpecs(values, categorySlug) {
  const fields = Object.fromEntries((SPEC_FIELDS[categorySlug] || []).map((f) => [f.key, f]));
  const specs = {};
  Object.entries(values).forEach(([key, value]) => {
    if (value === '' || value === null || value === undefined) return;
    const field = fields[key];
    if (!field) {
      if (!(key in SPEC_LABELS)) specs[key] = value;
    } else if (key === 'noiseCancelling') {
      specs[key] = value === true || value === 'true';
    } else if (field.number) {
      specs[key] = field.integer ? parseInt(value, 10) : parseFloat(value);
    } else {
      specs[key] = value;
    }
  });
  return specs;
}
