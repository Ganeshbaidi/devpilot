import { describe, expect, it } from 'vitest'
import { buildTree } from './buildTree'

describe('buildTree', () => {
  it('nests files in folders and puts folders first', () => {
    expect(
      buildTree(['README.md', 'src/App.jsx', 'src/test/setup.js']),
    ).toEqual([
      {
        name: 'src',
        path: 'src',
        children: [
          {
            name: 'test',
            path: 'src/test',
            children: [{ name: 'setup.js', path: 'src/test/setup.js' }],
          },
          { name: 'App.jsx', path: 'src/App.jsx' },
        ],
      },
      { name: 'README.md', path: 'README.md' },
    ])
  })

  it('returns an empty list when there are no files', () => {
    expect(buildTree([])).toEqual([])
  })
})
