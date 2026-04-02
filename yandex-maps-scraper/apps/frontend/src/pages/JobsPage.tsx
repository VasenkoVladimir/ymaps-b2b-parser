import { Card } from "../components/Card";
import { useJobs } from "../store/appStore";

export function JobsPage() {
  const { jobs, loading } = useJobs();

  return (
    <div className="page">
      <h1>Jobs</h1>
      <Card>
        {loading ? (
          <div>Loading...</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Status</th>
                <th>Region</th>
                <th>City</th>
                <th>Progress</th>
                <th>Message</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((job) => (
                <tr key={job.id}>
                  <td>{job.id}</td>
                  <td>{job.status}</td>
                  <td>{job.region}</td>
                  <td>{job.city}</td>
                  <td>
                    {job.progress_current}
                    {job.progress_total ? ` / ${job.progress_total}` : ""}
                  </td>
                  <td>{job.last_message ?? "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

