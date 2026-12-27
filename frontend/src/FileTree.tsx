import type { TreeNode } from './buildTree'

export default function FileTree({ nodes }: { nodes: TreeNode[] }) {
  return (
    <ul className="tree">
      {nodes.map((node) => (
        <li key={node.path}>
          {node.children ? (
            <details>
              <summary>{node.name}</summary>
              {/* A folder shows its contents using this same component. */}
              <FileTree nodes={node.children} />
            </details>
          ) : (
            <span className="tree-file">{node.name}</span>
          )}
        </li>
      ))}
    </ul>
  )
}
