import { Card } from "../components/Card";
import { useSettings } from "../store/appStore";

export function SettingsPage() {
  const settings = useSettings();

  return (
    <div className="page">
      <h1>Settings</h1>
      <Card>
        {!settings ? (
          <div>Loading...</div>
        ) : (
          <dl className="details">
            <div><dt>App</dt><dd>{settings.app_name}</dd></div>
            <div><dt>Environment</dt><dd>{settings.app_env}</dd></div>
            <div><dt>Browser</dt><dd>{settings.playwright_browser}</dd></div>
            <div><dt>Timeout</dt><dd>{settings.playwright_timeout_ms} ms</dd></div>
            <div><dt>Exports</dt><dd>{settings.exports_dir}</dd></div>
            <div><dt>Artifacts</dt><dd>{settings.artifacts_dir}</dd></div>
            <div><dt>Logs</dt><dd>{settings.logs_dir}</dd></div>
          </dl>
        )}
      </Card>
    </div>
  );
}

