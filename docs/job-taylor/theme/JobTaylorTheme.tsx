import type { ComponentPropsWithoutRef } from "react";
import "./job-taylor-theme.css";

export type JobTaylorMode = "light" | "dark" | "system";

type JobTaylorThemeProps = ComponentPropsWithoutRef<"div"> & {
  mode?: JobTaylorMode;
};

export function JobTaylorTheme({ mode = "system", ...props }: JobTaylorThemeProps) {
  return <div {...props} data-job-taylor={mode} />;
}

export function JobTaylorExample({ mode }: { mode?: JobTaylorMode }) {
  return (
    <JobTaylorTheme mode={mode} className="jt-preview">
      <article className="jt-card" aria-label="Example job posting">
        <span className="jt-meta">Northline Studio · Remote</span>
        <h2>Operations Analyst</h2>
        <p>Review the posting and tailor a resume using your relevant experience.</p>
        <button className="jt-button" type="button">Tailor resume</button>
      </article>
    </JobTaylorTheme>
  );
}

