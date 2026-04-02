import { useNavigate } from "react-router-dom";
import { createJob } from "../api/client";
import { Card } from "../components/Card";
import { JobForm } from "../components/JobForm";

export function NewJobPage() {
  const navigate = useNavigate();

  async function handleSubmit(payload: Record<string, unknown>) {
    await createJob(payload);
    navigate("/jobs");
  }

  return (
    <div className="page">
      <h1>New Job</h1>
      <Card>
        <JobForm onSubmit={handleSubmit} />
      </Card>
    </div>
  );
}

