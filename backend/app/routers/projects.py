from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import Project, Scan, ScanFinding, User
from app.schemas import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)


router = APIRouter(
    prefix="/projects",
    tags=["Projects"],
)


def get_owned_project(
    project_id: int,
    db: Session,
    user_id: int,
) -> Project:
    project = db.scalar(
        select(Project).where(
            Project.id == project_id,
            Project.user_id == user_id,
        )
    )

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    return project


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not data.name.strip():
        raise HTTPException(
            status_code=422,
            detail="Project name cannot be empty",
        )

    project = Project(
        user_id=current_user.id,
        name=data.name.strip(),
        description=data.description,
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


@router.get(
    "",
    response_model=list[ProjectResponse],
)
def list_projects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.scalars(
        select(Project)
        .where(Project.user_id == current_user.id)
        .order_by(Project.id)
    ).all()


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_owned_project(
        project_id, db, current_user.id
    )


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_owned_project(
        project_id, db, current_user.id
    )

    changes = data.model_dump(exclude_unset=True)

    if "name" in changes:
        if changes["name"] is None or not changes["name"].strip():
            raise HTTPException(
                status_code=422,
                detail="Project name cannot be empty",
            )
        project.name = changes["name"].strip()

    if "description" in changes:
        project.description = changes["description"]

    db.commit()
    db.refresh(project)

    return project


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    project = get_owned_project(
        project_id, db, current_user.id
    )

    db.delete(project)
    db.commit()


@router.get("/{project_id}/statistics")
def get_project_statistics(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Access is restricted to the project's owner.
    get_owned_project(project_id, db, current_user.id)

    total_scans = db.scalar(
        select(func.count(Scan.id))
        .where(Scan.project_id == project_id)
    ) or 0

    completed_scans = db.scalar(
        select(func.count(Scan.id))
        .where(
            Scan.project_id == project_id,
            Scan.status == "completed",
        )
    ) or 0

    failed_scans = db.scalar(
        select(func.count(Scan.id))
        .where(
            Scan.project_id == project_id,
            Scan.status == "failed",
        )
    ) or 0

    severity_rows = db.execute(
        select(
            ScanFinding.severity,
            func.count(ScanFinding.id),
        )
        .join(Scan, ScanFinding.scan_id == Scan.id)
        .where(
            Scan.project_id == project_id,
            Scan.status == "completed",
        )
        .group_by(ScanFinding.severity)
    ).all()

    severity_counts = {
        "CRITICAL": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
        "UNKNOWN": 0,
    }

    for severity, count in severity_rows:
        key = severity if severity in severity_counts else "UNKNOWN"
        severity_counts[key] += count

    return {
        "project_id": project_id,
        "total_scans": total_scans,
        "completed_scans": completed_scans,
        "failed_scans": failed_scans,
        "total_findings": sum(severity_counts.values()),
        "severity_counts": severity_counts,
    }
