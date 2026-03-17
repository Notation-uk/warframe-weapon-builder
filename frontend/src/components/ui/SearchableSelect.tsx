import { useEffect, useRef, useState, type ReactNode } from 'react';

interface SearchableSelectProps<T> {
  items: T[];
  onSelect: (item: T) => void;
  renderItem: (item: T) => ReactNode;
  filterFn: (item: T, query: string) => boolean;
  placeholder?: string;
  selectedLabel?: string;
  className?: string;
}

export default function SearchableSelect<T>({
  items,
  onSelect,
  renderItem,
  filterFn,
  placeholder = 'Select...',
  selectedLabel,
  className = '',
}: SearchableSelectProps<T>) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const containerRef = useRef<HTMLDivElement>(null);

  // Close dropdown on click outside
  useEffect(() => {
    function handleClickOutside(e: MouseEvent) {
      if (
        containerRef.current &&
        !containerRef.current.contains(e.target as Node)
      ) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const filtered = query
    ? items.filter((item) => filterFn(item, query))
    : items;

  return (
    <div ref={containerRef} className={`relative ${className}`}>
      {/* Trigger / collapsed view */}
      <button
        type="button"
        onClick={() => {
          setOpen(!open);
          if (!open) setQuery('');
        }}
        className="flex w-full items-center justify-between rounded border border-[#2a3548] bg-[#131924] px-3 py-2 text-sm text-[#e0e6ed] transition-colors hover:border-[#00bfff]"
      >
        <span className={selectedLabel ? 'text-[#e0e6ed]' : 'text-[#8899aa]'}>
          {selectedLabel ?? placeholder}
        </span>
        <svg
          className={`ml-2 h-4 w-4 text-[#8899aa] transition-transform ${open ? 'rotate-180' : ''}`}
          xmlns="http://www.w3.org/2000/svg"
          fill="none"
          viewBox="0 0 24 24"
          strokeWidth={2}
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {/* Dropdown */}
      {open && (
        <div className="absolute z-40 mt-1 w-full rounded border border-[#2a3548] bg-[#131924] shadow-lg">
          {/* Search input */}
          <div className="border-b border-[#2a3548] p-2">
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search..."
              autoFocus
              className="w-full rounded border border-[#2a3548] bg-[#0a0e14] px-2 py-1.5 text-sm text-[#e0e6ed] placeholder-[#8899aa] outline-none focus:border-[#00bfff]"
            />
          </div>

          {/* Item list */}
          <ul className="max-h-60 overflow-y-auto">
            {filtered.length === 0 ? (
              <li className="px-3 py-2 text-sm text-[#8899aa]">No results</li>
            ) : (
              filtered.map((item, idx) => (
                <li
                  key={idx}
                  onClick={() => {
                    onSelect(item);
                    setOpen(false);
                    setQuery('');
                  }}
                  className="cursor-pointer px-3 py-2 text-sm text-[#e0e6ed] transition-colors hover:bg-[#1a2233]"
                >
                  {renderItem(item)}
                </li>
              ))
            )}
          </ul>
        </div>
      )}
    </div>
  );
}
