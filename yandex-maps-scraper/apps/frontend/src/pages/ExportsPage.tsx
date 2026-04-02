import { useState } from "react";
import { createExport } from "../api/client";
import { Card } from "../components/Card";

export function ExportsPage() {
  const [result, setResult] = useState<string>("");

  async function exportFormat(format: "csv" | "jsonl") {
    const response = await createExport(format);
    setResult(response.path);
  }

  return (
    <div className="page">
      <h1>Exports</h1>
      <Card>
        <div className="actions">
          <button className="button" onClick={() => exportFormat("csv")}>Export CSV</button>
          <button className="button button--secondary" onClick={() => exportFormat("jsonl")}>Export JSONL</button>
        </div>
        <div>{result ? `Created: ${result}` : "No exports yet."}</div>
      </Card>
    </div>
  );
}

