import type { SourceId } from '../types'
import { SOURCE_LABELS } from '../utils/format'
import styles from './SourceTag.module.css'

export function SourceTag({ source }: { source: SourceId }) {
  return (
    <span className={styles.tag} data-source={source}>
      {SOURCE_LABELS[source]}
    </span>
  )
}
