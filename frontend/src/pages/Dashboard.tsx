
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  getProjects,
  getScanHistory,
  getScanDetails,
} from "../services/api";

type Props = {
  token: string;
};

type RecentScan = {
  scanId: number;
  projectId: number;
  projectName: string;
  status: string;
  createdAt: string;
};

type DashboardData = {
  projects: number;
  completedScans: number;
  findings: number;
  recentScans: RecentScan[];
};

export default function Dashboard({ token }: Props) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;

    async function loadDashboard() {
      setLoading(true);
      setError("");
      setData(null);

      try {
        const projects = await getProjects(token);

        const histories = await Promise.all(
          projects.map(async (project) => {
            const scans = await getScanHistory(
              token,
              project.id
            );

            return scans.map((scan) => ({
              scanId: scan.scan_id,
              projectId: project.id,
              projectName: project.name,
              status: scan.status,
              createdAt: scan.created_at,
            }));
          })
        );

        const allScans = histories.flat();

        const completed = allScans.filter(
          (scan) => scan.status === "completed"
        );

        const details = await Promise.all(
          completed.map((scan) =>
            getScanDetails(
              token,
              scan.projectId,
              scan.scanId
            )
          )
        );

        const findingCount = details.reduce(
          (total, scan) => total + scan.findings.length,
          0
        );

        const recentScans = [...allScans]
          .sort(
            (a, b) =>
              new Date(b.createdAt).getTime() -
              new Date(a.createdAt).getTime()
          )
          .slice(0, 5);

        if (!cancelled) {
          setData({
            projects: projects.length,
            completedScans: completed.length,
            findings: findingCount,
            recentScans,
          });
        }
      } catch (err) {
        if (!cancelled) {
          setError(
            err instanceof Error
              ? err.message
              : "Cannot load dashboard."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadDashboard();

    return () => {
      cancelled = true;
    };
  }, [token]);

  return (
    <main className="page-content">
      <div className="page-heading">
        <div>
          <span className="eyebrow">OVERVIEW</span>
          <h1>Security Dashboard</h1>
          <p>
            Monitor dependencies, configurations and
            security findings.
          </p>
        </div>

        <Link
          to="/projects"
          className="primary-button button-link"
        >
          View projects
        </Link>
      </div>

      {error && (
        <p role="alert" className="scan-muted">
          Unable to load statistics: {error}
        </p>
      )}

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-label">
            Total projects
          </div>
          <div className="stat-value">
            {loading ? "..." : data?.projects ?? "-"}
          </div>
          <div className="stat-description">
            Your registered projects
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">
            Completed scans
          </div>
          <div className="stat-value">
            {loading
              ? "..."
              : data?.completedScans ?? "-"}
          </div>
          <div className="stat-description">
            Successfully completed analyses
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-label">
            Security findings
          </div>
          <div className="stat-value">
            {loading ? "..." : data?.findings ?? "-"}
          </div>
          <div className="stat-description">
            Findings across completed scans
          </div>
        </div>
      </div>

      <section className="section-card">
        <div className="section-heading">
          <h2>Security analyzers</h2>
          <p>
            Available and planned analysis modules.
          </p>
        </div>

        <div className="analyzers-grid">
          <div className="analyzer-card">
            <span className="analyzer-icon">PY</span>
            <h3>Python dependencies</h3>
            <p>
              Identify known vulnerabilities in
              requirements.txt files.
            </p>
            <span className="status-label">
              Available
            </span>
          </div>

          <div className="analyzer-card">
            <span className="analyzer-icon">DK</span>
            <h3>Dockerfile analysis</h3>
            <p>
              Find unsafe Dockerfile instructions.
            </p>
            <span className="status-label">
              Planned
            </span>
          </div>

          <div className="analyzer-card">
            <span className="analyzer-icon">DC</span>
            <h3>Docker Compose</h3>
            <p>
              Check container privileges and
              security settings.
            </p>
            <span className="status-label">
              Planned
            </span>
          </div>

          <div className="analyzer-card">
            <span className="analyzer-icon">ENV</span>
            <h3>Environment configuration</h3>
            <p>
              Detect potential secrets and insecure
              configuration flags.
            </p>
            <span className="status-label">
              Planned
            </span>
          </div>
        </div>
      </section>

      <section className="section-card">
        <div className="section-heading">
          <h2>Recent activity</h2>
          <p>Five most recent security scans.</p>
        </div>

        {loading && <p>Loading scans...</p>}

        {!loading && data?.recentScans.length === 0 && (
          <div className="empty-state">
            <h3>No activity available</h3>
            <p>
              Run your first scan to see activity.
            </p>
          </div>
        )}

        {!loading &&
          data?.recentScans.map((scan) => (
            <div
              className="scan-finding"
              key={`${scan.projectId}-${scan.scanId}`}
            >
              <strong>{scan.projectName}</strong>
              <p>
                Scan #{scan.scanId} - {scan.status}
              </p>
              <p>
                {new Date(
                  scan.createdAt
                ).toLocaleString()}
              </p>
              <Link to="/scan">
                View scans
              </Link>
            </div>
          ))}
      </section>
    </main>
  );
}
