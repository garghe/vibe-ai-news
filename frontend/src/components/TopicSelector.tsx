import type { Topic } from "../types";

interface TopicSelectorProps {
  topics: Topic[];
  selected: string;
  onChange: (key: string) => void;
}

/** Dropdown for selecting a news topic. */
function TopicSelector({ topics, selected, onChange }: TopicSelectorProps) {
  return (
    <select
      className="topic-selector"
      value={selected}
      onChange={(e) => onChange(e.target.value)}
      aria-label="Select news topic"
    >
      {topics.map((t) => (
        <option key={t.key} value={t.key}>
          {t.label}
        </option>
      ))}
    </select>
  );
}

export default TopicSelector;
