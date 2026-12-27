export type TreeNode = {
  name: string
  path: string
  // Folders have children. Files do not.
  children?: TreeNode[]
}

// Turns ["src/App.jsx", "README.md"] into nested folders and files.
export function buildTree(paths: string[]): TreeNode[] {
  const root: TreeNode[] = []

  for (const path of paths) {
    const parts = path.split('/')
    let level = root

    parts.forEach((name, index) => {
      const isFile = index === parts.length - 1
      if (isFile) {
        level.push({ name, path })
        return
      }

      let folder = level.find((node) => node.name === name && node.children)
      if (!folder) {
        folder = {
          name,
          path: parts.slice(0, index + 1).join('/'),
          children: [],
        }
        level.push(folder)
      }
      level = folder.children as TreeNode[]
    })
  }

  return sortNodes(root)
}

// Folders first, then files, each in alphabetical order.
function sortNodes(nodes: TreeNode[]): TreeNode[] {
  return nodes
    .map((node) =>
      node.children ? { ...node, children: sortNodes(node.children) } : node,
    )
    .sort((a, b) => {
      if (Boolean(a.children) !== Boolean(b.children)) {
        return a.children ? -1 : 1
      }
      return a.name.localeCompare(b.name)
    })
}
