import {
  COORDINATE_FEATURE_NAMES,
} from "./datasetValidation";

const METADATA_COLUMNS = [
  "sample_id",
  "language",
  "label",
  "signer_id",
  "session_id",
  "captured_at",
  "camera_width",
  "camera_height",
  "left_present",
  "right_present",
  "left_handedness_confidence",
  "right_handedness_confidence",
  "inter_wrist_distance",
];

function csvCell(value) {
  const text = String(value ?? "");
  return `"${text.replaceAll('"', '""')}"`;
}

export function recordsToCsv(records) {
  const headers = [...METADATA_COLUMNS, ...COORDINATE_FEATURE_NAMES];

  const rows = records.map((record) => {
    const f = record.features;
    const metadata = [
      record.sample_id,
      record.language,
      record.label,
      record.signer_id,
      record.session_id,
      record.captured_at,
      record.camera_width,
      record.camera_height,
      f[126],
      f[127],
      f[128],
      f[129],
      f[130],
    ];

    return [...metadata, ...f.slice(0, 126)].map(csvCell).join(",");
  });

  return [headers.map(csvCell).join(","), ...rows].join("\r\n");
}

export function downloadCsv(records, filename) {
  if (!records.length) throw new Error("There are no samples to export.");

  const blob = new Blob(["\uFEFF", recordsToCsv(records)], {
    type: "text/csv;charset=utf-8;",
  });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");

  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}