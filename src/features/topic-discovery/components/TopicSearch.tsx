import {
  Bot,
  BrainCircuit,
  CodeXml,
  Leaf,
  Palette,
  Rocket,
  Search,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react'
import { useState, type SubmitEvent } from 'react'
import styles from './TopicSearch.module.css'

const SUGGESTED_TOPICS = [
  { name: 'Latest AI updates', icon: BrainCircuit },
  { name: 'Startups', icon: TrendingUp },
  { name: 'Space exploration', icon: Rocket },
  { name: 'Climate tech', icon: Leaf },
  { name: 'Web development', icon: CodeXml },
  { name: 'Cybersecurity', icon: ShieldCheck },
  { name: 'Robotics', icon: Bot },
  { name: 'Product design', icon: Palette },
]

interface TopicSearchProps {
  topic: string
  onSearch: (topic: string) => void
}

export function TopicSearch({ topic, onSearch }: TopicSearchProps) {
  const [text, setText] = useState(topic)

  function search(value: string) {
    setText(value)
    onSearch(value)
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = text.trim()
    if (value.length >= 2) search(value)
  }

  return (
    <div className={styles.wrapper} data-layout={topic ? 'row' : 'tiles'}>
      <form className={styles.form} role="search" onSubmit={handleSubmit}>
        <label className="visually-hidden" htmlFor="topic">
          Topics or tags, separated by commas
        </label>
        <Search className={styles.icon} size={20} aria-hidden />
        <input
          id="topic"
          className={styles.input}
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="AI, robotics, #startups"
          minLength={2}
          maxLength={100}
          required
        />
        <button type="submit" data-variant="primary">
          Search
        </button>
      </form>
      <div className={styles.suggestions} role="group" aria-label="Suggested topics">
        {SUGGESTED_TOPICS.map(({ name, icon: Icon }) => (
          <button
            key={name}
            type="button"
            aria-pressed={name === topic}
            onClick={() => search(name)}
          >
            <Icon aria-hidden />
            {name}
          </button>
        ))}
      </div>
    </div>
  )
}
