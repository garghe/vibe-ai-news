import { useState } from "react";

interface SearchBoxProps {
  onSearch: (query: string) => void;
  onClear: () => void;
  placeholder?: string;
}

/** Search input for filtering news. */
function SearchBox({ onSearch, onClear, placeholder = "Search news…" }: SearchBoxProps) {
  const [value, setValue] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSearch(value);
  };

  const handleClear = () => {
    setValue("");
    onClear();
  };

  return (
    <form className="search-box" role="search" onSubmit={handleSubmit}>
      <input
        type="search"
        className="search-box__input"
        placeholder={placeholder}
        aria-label="Search news"
        value={value}
        onChange={(e) => setValue(e.target.value)}
      />
      <button type="submit" className="search-box__btn" aria-label="Search">
        Search
      </button>
      {value && (
        <button
          type="button"
          className="search-box__clear"
          onClick={handleClear}
          aria-label="Clear search"
        >
          Clear
        </button>
      )}
    </form>
  );
}

export default SearchBox;
