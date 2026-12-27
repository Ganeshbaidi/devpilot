import DiffView from './DiffView'

const EXAMPLE_DIFF = `@@ -42,3 +42,6 @@
   <button type="submit">Load files</button>
+  <button type="button" onClick={clearUrl}>
+    Clear
+  </button>
 </form>
`

// Shown on the start page, so visitors can see what DevPilot makes.
export default function ExampleChange() {
  return (
    <section className="example" aria-label="Example of a suggested change">
      <p className="subtitle">Example task</p>
      <p className="example-task">Add a clear button next to the URL box</p>
      <p className="subtitle">Suggested change</p>
      <DiffView path="src/RepoExplorer.tsx" diff={EXAMPLE_DIFF} />
    </section>
  )
}
