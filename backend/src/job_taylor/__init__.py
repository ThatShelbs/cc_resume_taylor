"""
Job Taylor: tailors a candidate's real career history to one job posting.

    job_taylor.pipeline   the resume pipeline (CLI): parsing, the Claude calls,
                             validation guards, docx/pdf output
    job_taylor.api        the local browser app's FastAPI backend, which runs the
                             pipeline as a subprocess for every generation
    job_taylor.config     where everything lives (repo, skills, data folders)
    job_taylor.launcher   starts the app and opens it in the browser
"""

__version__ = "1.0.0"
