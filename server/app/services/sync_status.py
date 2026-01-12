"""Sync Status Store - 노션 페이지 동기화 작업 상태 관리

인메모리 딕셔너리로 동기화 작업의 진행 상태를 추적합니다.
서버 재시작 시 상태가 소실되지만 MVP에서는 수용 가능합니다.
"""

import uuid
import threading
from datetime import datetime
from typing import Dict, Literal, Optional
from dataclasses import dataclass, field


@dataclass
class SyncTask:
    """동기화 작업 정보"""

    task_id: str
    status: Literal["pending", "processing", "completed", "failed"] = "pending"
    progress: int = 0  # 완료된 페이지 수
    total: int = 0  # 전체 페이지 수
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)


class SyncStatusStore:
    """싱글톤 패턴의 Task Status 저장소"""

    _instance: Optional["SyncStatusStore"] = None
    _lock = threading.Lock()

    def __new__(cls):
        """싱글톤 인스턴스 생성"""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        """초기화 (최초 한 번만 실행)"""
        if self._initialized:
            return

        self._tasks: Dict[str, SyncTask] = {}
        self._task_lock = threading.Lock()
        self._initialized = True

    def create_task(self, total: int) -> str:
        """
        새 작업 생성

        Args:
            total: 전체 페이지 수

        Returns:
            task_id: UUID 형식의 작업 ID
        """
        task_id = str(uuid.uuid4())

        with self._task_lock:
            self._tasks[task_id] = SyncTask(
                task_id=task_id,
                status="pending",
                progress=0,
                total=total,
            )

        return task_id

    def set_total(self, task_id: str, total: int) -> bool:
        """
        전체 페이지 수 업데이트 (sync-all-pages에서 사용)

        Args:
            task_id: 작업 ID
            total: 전체 페이지 수

        Returns:
            성공 여부
        """
        with self._task_lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.total = total
            return True

    def update_progress(self, task_id: str, progress: int) -> bool:
        """
        진행률 업데이트

        Args:
            task_id: 작업 ID
            progress: 완료된 페이지 수

        Returns:
            성공 여부
        """
        with self._task_lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.status = "processing"
            task.progress = progress
            return True

    def set_completed(self, task_id: str) -> bool:
        """
        작업 완료 표시

        Args:
            task_id: 작업 ID

        Returns:
            성공 여부
        """
        with self._task_lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.status = "completed"
            task.progress = task.total
            return True

    def set_failed(self, task_id: str, error: str) -> bool:
        """
        작업 실패 표시

        Args:
            task_id: 작업 ID
            error: 에러 메시지

        Returns:
            성공 여부
        """
        with self._task_lock:
            task = self._tasks.get(task_id)
            if not task:
                return False

            task.status = "failed"
            task.error = error
            return True

    def get_task(self, task_id: str) -> Optional[SyncTask]:
        """
        작업 상태 조회

        Args:
            task_id: 작업 ID

        Returns:
            작업 정보 (없으면 None)
        """
        with self._task_lock:
            return self._tasks.get(task_id)

    def cleanup_old_tasks(self, max_age_hours: int = 24):
        """
        오래된 작업 정리 (선택적)

        Args:
            max_age_hours: 최대 보관 시간 (시간 단위)
        """
        with self._task_lock:
            now = datetime.now()
            to_remove = []

            for task_id, task in self._tasks.items():
                age = (now - task.created_at).total_seconds() / 3600
                if age > max_age_hours:
                    to_remove.append(task_id)

            for task_id in to_remove:
                del self._tasks[task_id]

    def get_all_tasks(self) -> Dict[str, SyncTask]:
        """모든 작업 조회 (디버깅용)"""
        with self._task_lock:
            return self._tasks.copy()
