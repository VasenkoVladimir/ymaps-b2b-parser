import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Organization, fetchOrganization } from "../api/client";
import { Card } from "../components/Card";

export function OrganizationDetailsPage() {
  const { id = "" } = useParams();
  const [organization, setOrganization] = useState<Organization | null>(null);

  useEffect(() => {
    fetchOrganization(id).then(setOrganization);
  }, [id]);

  if (!organization) {
    return <div className="page">Loading...</div>;
  }

  return (
    <div className="page">
      <h1>{organization.title}</h1>
      <Card>
        <dl className="details">
          <div><dt>Category</dt><dd>{organization.primary_category ?? "-"}</dd></div>
          <div><dt>Address</dt><dd>{organization.address_full ?? "-"}</dd></div>
          <div><dt>City</dt><dd>{organization.city ?? "-"}</dd></div>
          <div><dt>Phones</dt><dd>{organization.phones_json.join(", ") || "-"}</dd></div>
          <div><dt>Websites</dt><dd>{organization.websites_json.join(", ") || "-"}</dd></div>
          <div><dt>Rating</dt><dd>{organization.rating ?? "-"}</dd></div>
          <div><dt>Reviews</dt><dd>{organization.reviews_count ?? "-"}</dd></div>
          <div><dt>Source URL</dt><dd>{organization.source_url ?? "-"}</dd></div>
          <div><dt>Raw HTML</dt><dd>{organization.raw_html_path ?? "-"}</dd></div>
        </dl>
      </Card>
    </div>
  );
}

