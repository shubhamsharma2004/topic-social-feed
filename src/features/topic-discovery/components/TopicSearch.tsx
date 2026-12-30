import { useState, type SubmitEvent } from 'react'
import styles from './TopicSearch.module.css'

const SUGGESTED_TOPICS = [
  'Artificial intelligence',
  'Startups',
  'Climate tech',
  'Space exploration',
  'Web development',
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
    <div className={styles.wrapper}>
      <form className={styles.form} role="search" onSubmit={handleSubmit}>
        <label className="visually-hidden" htmlFor="topic">
          Topic
        </label>
        <input
          id="topic"
          className={styles.input}
          value={text}
          onChange={(event) => setText(event.target.value)}
          placeholder="Any topic, such as electric cars"
          minLength={2}
          maxLength={100}
          required
        />
        <button type="submit" data-variant="primary">
          Search
        </button>
      </form>
      <div className={styles.suggestions} role="group" aria-label="Suggested topics">
        {SUGGESTED_TOPICS.map((suggestion) => (
          <button
            key={suggestion}
            type="button"
            aria-pressed={suggestion === topic}
            onClick={() => search(suggestion)}
          >
            {suggestion}
          </button>
        ))}
      </div>
    </div>
  )
}
