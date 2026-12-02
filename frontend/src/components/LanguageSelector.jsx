import { Languages } from "lucide-react";

export default function LanguageSelector({
  languages = [],
  value,
  onChange,
  loading = false,
  disabled = false,
}) {
  return (
    <label className="field-label">
      <span className="field-label__heading">
        <Languages size={16} />
        Recognition language
      </span>

      <select
        className="select-control"
        value={value}
        onChange={(event) => onChange(event.target.value)}
        disabled={disabled || loading || languages.length === 0}
      >
        {loading ? (
          <option value="">Loading languages...</option>
        ) : languages.length === 0 ? (
          <option value="">No languages available</option>
        ) : (
          languages.map((language) => (
            <option key={language.code} value={language.code}>
              {language.name}
            </option>
          ))
        )}
      </select>
    </label>
  );
}