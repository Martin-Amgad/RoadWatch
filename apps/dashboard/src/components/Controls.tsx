import { useId } from 'react';
import { ChevronDown, Search } from 'lucide-react';
import './controls.css';

/** "Category: All ⌄" — a native <select> styled to read as one label. */
export function FilterSelect<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: readonly { value: T; label: string }[];
  onChange: (value: T) => void;
}) {
  const id = useId();
  return (
    <div className={`filter-select ${value !== options[0]?.value ? 'is-set' : ''}`}>
      <label htmlFor={id} className="filter-select__label">
        {label}:
      </label>
      <select id={id} value={value} onChange={(event) => onChange(event.target.value as T)}>
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
      <ChevronDown size={14} className="filter-select__chevron" aria-hidden />
    </div>
  );
}

export function SearchField({
  value,
  onChange,
  placeholder,
  label,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  label: string;
}) {
  return (
    <div className="search-field">
      <Search size={15} className="search-field__icon" aria-hidden />
      <input
        type="search"
        value={value}
        placeholder={placeholder}
        aria-label={label}
        maxLength={80}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}

/** Previous · 1 2 3 … 15 · Next */
export function Pagination({
  page,
  pageCount,
  onChange,
}: {
  page: number;
  pageCount: number;
  onChange: (page: number) => void;
}) {
  if (pageCount <= 1) {
    return (
      <nav className="pagination" aria-label="Pagination">
        <button type="button" className="btn btn--secondary btn--sm" disabled>
          Previous
        </button>
        <span className="pagination__page is-current" aria-current="page">
          1
        </span>
        <button type="button" className="btn btn--secondary btn--sm" disabled>
          Next
        </button>
      </nav>
    );
  }

  const pages = new Set([1, pageCount, page - 1, page, page + 1].filter((p) => p >= 1 && p <= pageCount));
  const ordered = [...pages].sort((a, b) => a - b);

  return (
    <nav className="pagination" aria-label="Pagination">
      <button
        type="button"
        className="btn btn--secondary btn--sm"
        disabled={page <= 1}
        onClick={() => onChange(page - 1)}
      >
        Previous
      </button>
      {ordered.map((p, i) => (
        <span key={p} className="pagination__group">
          {i > 0 && p - ordered[i - 1] > 1 && <span className="pagination__gap">…</span>}
          {p === page ? (
            <span className="pagination__page is-current" aria-current="page">
              {p}
            </span>
          ) : (
            <button type="button" className="pagination__page" onClick={() => onChange(p)} aria-label={`Page ${p}`}>
              {p}
            </button>
          )}
        </span>
      ))}
      <button
        type="button"
        className="btn btn--secondary btn--sm"
        disabled={page >= pageCount}
        onClick={() => onChange(page + 1)}
      >
        Next
      </button>
    </nav>
  );
}
