import { Link, useSearchParams } from "react-router-dom";
import { Card } from "../components/Card";
import { useOrganizations } from "../store/appStore";

export function OrganizationsPage() {
  const [searchParams] = useSearchParams();
  const jobId = searchParams.get("job_id") ?? undefined;
  const { organizations, loading } = useOrganizations(jobId);

  return (
    <div className="page">
      <h1>Organizations</h1>
      <Card>
        {loading ? (
          <div>Loading...</div>
        ) : (
          <table className="table">
            <thead>
              <tr>
                <th>Title</th>
                <th>Category</th>
                <th>City</th>
                <th>Address</th>
              </tr>
            </thead>
            <tbody>
              {organizations.map((organization) => (
                <tr key={organization.id}>
                  <td>
                    <Link to={`/organizations/${organization.id}`}>{organization.title}</Link>
                  </td>
                  <td>{organization.primary_category ?? "-"}</td>
                  <td>{organization.city ?? "-"}</td>
                  <td>{organization.address_full ?? "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

