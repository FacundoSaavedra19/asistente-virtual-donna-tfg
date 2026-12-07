// Tests for the lip-sync debug log helpers. Run with: npm test
import { test, describe } from 'node:test'
import assert from 'node:assert/strict'

import { LIP_SYNC_CSV_HEADER, isLipSyncDebug, lipSyncToCsv } from '../app/utils/lipSyncDebug.ts'

describe('isLipSyncDebug', () => {
  test('is on only with debug=lipsync', () => {
    assert.equal(isLipSyncDebug('?debug=lipsync'), true)
    assert.equal(isLipSyncDebug('?tab=chat&debug=lipsync'), true)
  })

  test('is off without the parameter or with another value', () => {
    assert.equal(isLipSyncDebug(''), false)
    assert.equal(isLipSyncDebug('?debug=other'), false)
    assert.equal(isLipSyncDebug('?debug=LIPSYNC'), false)
    assert.equal(isLipSyncDebug('?lipsync'), false)
  })
})

describe('lipSyncToCsv', () => {
  test('writes the header and one row per sample', () => {
    const csv = lipSyncToCsv([
      { t: 1000.5, audioTime: 0.016, viseme: 'sil', jawOpen: 0 },
      { t: 1017.2, audioTime: 0.033, viseme: 'aa', jawOpen: 0.157 }
    ])
    assert.equal(
      csv,
      `${LIP_SYNC_CSV_HEADER}\n1000.5,0.016,sil,0\n1017.2,0.033,aa,0.157\n`
    )
  })

  test('an empty log is just the header', () => {
    assert.equal(lipSyncToCsv([]), `${LIP_SYNC_CSV_HEADER}\n`)
  })
})
