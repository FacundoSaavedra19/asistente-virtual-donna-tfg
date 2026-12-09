/**
 * Lip-sync debug log, enabled with `?debug=lipsync` in the URL.
 * While Donna speaks, the avatar stores one sample per frame in
 * `window.__donnaLipSync`, so the delay between audio and mouth can be measured.
 */

/** One animation frame while the answer audio is playing. */
export interface LipSyncSample {
  /** performance.now() of the frame, in milliseconds. */
  t: number
  /** audio.currentTime, in seconds. */
  audioTime: number
  /** Viseme returned by visemeAt() for that audio time. */
  viseme: string
  /** Smoothed jawOpen weight of the model after this frame (0..1). */
  jawOpen: number
}

declare global {
  interface Window {
    __donnaLipSync?: LipSyncSample[]
    /** Returns the log as CSV text (e.g. `copy(__donnaLipSyncCsv())`). */
    __donnaLipSyncCsv?: () => string
    /** Downloads the log as donna-lipsync.csv. */
    __donnaLipSyncDownload?: () => void
  }
}

export const LIP_SYNC_CSV_HEADER = 't,audioTime,viseme,jawOpen'

/** true when the query string has `debug=lipsync`. */
export function isLipSyncDebug(search: string): boolean {
  return new URLSearchParams(search).get('debug') === 'lipsync'
}

/** Converts the samples to CSV, one row per frame. */
export function lipSyncToCsv(samples: readonly LipSyncSample[]): string {
  const rows = samples.map(({ t, audioTime, viseme, jawOpen }) =>
    [t, audioTime, viseme, jawOpen].join(',')
  )
  return [LIP_SYNC_CSV_HEADER, ...rows].join('\n') + '\n'
}

/** Saves the CSV text as a file through a temporary download link. */
export function downloadCsv(csv: string, filename: string): void {
  const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }))
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  // Revoke after the click has started the download.
  setTimeout(() => URL.revokeObjectURL(url), 0)
}
