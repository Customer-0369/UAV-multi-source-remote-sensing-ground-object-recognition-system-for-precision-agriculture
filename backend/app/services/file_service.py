"""
文件上传和管理服务
"""

import os
import uuid
import shutil
import json
from pathlib import Path
from typing import Optional, List
from datetime import datetime
from fastapi import UploadFile


class FileService:
    """文件服务类"""

    def __init__(self, upload_dir: str = "uploads"):
        """
        初始化文件服务

        Args:
            upload_dir: 上传文件存储目录
        """
        self.upload_dir = Path(upload_dir)
        self._ensure_directories()

    def _ensure_directories(self):
        """确保必要的目录存在"""
        directories = [
            self.upload_dir,
            self.upload_dir / "images" / "rgb",
            self.upload_dir / "images" / "nir",
            self.upload_dir / "metadata" / "csv",
            self.upload_dir / "metadata" / "manifests",
            self.upload_dir / "results" / "detection",
            self.upload_dir / "results" / "inversion",
            self.upload_dir / "results" / "diagnosis"
        ]

        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)

    async def save_upload_file(
        self,
        file: UploadFile,
        mission_id: str,
        file_type: str = "rgb",
        index: int = 0
    ) -> str:
        """
        保存上传的文件

        Args:
            file: 上传的文件
            mission_id: 任务ID
            file_type: 文件类型 (rgb, nir)
            index: 序号索引，用于保证配对顺序

        Returns:
            保存的文件路径
        """
        # 生成带序号的唯一文件名: {mission_id}_{index:04d}_{uuid8hex}{ext}
        file_extension = Path(file.filename).suffix
        unique_filename = f"{mission_id}_{index:04d}_{uuid.uuid4().hex[:8]}{file_extension}"

        # 确定保存路径
        if file_type in ["rgb", "nir"]:
            save_path = self.upload_dir / "images" / file_type / unique_filename
        elif file_type == "csv":
            save_path = self.upload_dir / "metadata" / "csv" / unique_filename
        else:
            save_path = self.upload_dir / "images" / unique_filename

        # 保存文件
        try:
            with open(save_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            return str(save_path)

        except Exception as e:
            raise Exception(f"文件保存失败: {e}")

    async def save_multiple_files(
        self,
        files: List[UploadFile],
        mission_id: str,
        file_type: str = "rgb"
    ) -> List[str]:
        """
        批量保存文件

        Args:
            files: 上传的文件列表
            mission_id: 任务ID
            file_type: 文件类型

        Returns:
            保存的文件路径列表
        """
        saved_paths = []
        manifest_records = []

        # 查询已有文件数量，确定起始索引，防止追加上传时冲突
        existing = self.get_mission_files(mission_id, file_type)
        start_index = len(existing)

        for i, file in enumerate(files):
            try:
                file_index = start_index + i
                original_filename = file.filename or ""
                path = await self.save_upload_file(
                    file, mission_id, file_type, index=file_index
                )
                saved_paths.append(path)
                saved_path = Path(path)
                manifest_records.append({
                    "saved_path": path,
                    "saved_filename": saved_path.name,
                    "original_filename": Path(original_filename).name,
                    "file_type": file_type,
                    "index": file_index,
                    "uploaded_at": datetime.now().isoformat(timespec="seconds")
                })
            except Exception as e:
                print(f"Warning: file {file.filename} save failed: {e}")
                continue

        self._append_manifest_records(mission_id, manifest_records)
        return saved_paths

    def get_mission_files(
        self,
        mission_id: str,
        file_type: Optional[str] = None
    ) -> List[str]:
        """
        获取任务的所有文件

        Args:
            mission_id: 任务ID
            file_type: 文件类型过滤 (rgb, nir)

        Returns:
            文件路径列表
        """
        files = []

        if file_type:
            if file_type == "csv":
                search_dir = self.upload_dir / "metadata" / "csv"
            else:
                search_dir = self.upload_dir / "images" / file_type
        else:
            search_dir = self.upload_dir / "images"

        if search_dir.exists():
            for file_path in search_dir.rglob(f"{mission_id}_*"):
                if file_path.is_file():
                    files.append(str(file_path))

        # 按文件名排序，零填充序号保证字典序 = 上传序
        files.sort(key=lambda p: Path(p).name)

        return files

    def _manifest_path(self, mission_id: str) -> Path:
        return self.upload_dir / "metadata" / "manifests" / f"{mission_id}.json"

    def _load_manifest(self, mission_id: str) -> List[dict]:
        manifest_path = self._manifest_path(mission_id)
        if not manifest_path.exists():
            return []

        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _write_manifest(self, mission_id: str, records: List[dict]):
        manifest_path = self._manifest_path(mission_id)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=2)

    def _append_manifest_records(self, mission_id: str, records: List[dict]):
        if not records:
            return
        manifest = self._load_manifest(mission_id)
        manifest.extend(records)
        manifest.sort(key=lambda r: (str(r.get("file_type", "")), int(r.get("index", 0)), str(r.get("saved_filename", ""))))
        self._write_manifest(mission_id, manifest)

    def get_mission_file_records(
        self,
        mission_id: str,
        file_type: Optional[str] = None
    ) -> List[dict]:
        """获取任务文件记录，包含保存路径和上传时的原始文件名。"""
        manifest = self._load_manifest(mission_id)
        records = []
        seen_paths = set()

        for record in manifest:
            saved_path = record.get("saved_path")
            if not saved_path:
                continue
            if file_type and record.get("file_type") != file_type:
                continue
            if Path(saved_path).exists():
                records.append(record)
                seen_paths.add(str(saved_path))

        for path in self.get_mission_files(mission_id, file_type):
            if path in seen_paths:
                continue
            p = Path(path)
            inferred_type = file_type
            if inferred_type is None:
                if p.parent.name in {"rgb", "nir"}:
                    inferred_type = p.parent.name
                elif p.parent.name == "csv":
                    inferred_type = "csv"
            records.append({
                "saved_path": path,
                "saved_filename": p.name,
                "original_filename": p.name,
                "file_type": inferred_type,
                "index": self._extract_saved_index(p.name),
                "uploaded_at": None
            })

        records.sort(key=lambda r: (int(r.get("index") or 0), str(r.get("saved_filename", ""))))
        return records

    def _extract_saved_index(self, filename: str) -> int:
        match = filename.split("_")
        if len(match) >= 2:
            try:
                return int(match[1])
            except ValueError:
                return 0
        return 0

    def delete_mission_files(self, mission_id: str) -> int:
        """
        删除任务的所有文件

        Args:
            mission_id: 任务ID

        Returns:
            删除的文件数量
        """
        deleted_count = 0

        # 删除图像文件
        for file_type in ["rgb", "nir"]:
            file_dir = self.upload_dir / "images" / file_type
            if file_dir.exists():
                for file_path in file_dir.glob(f"{mission_id}_*"):
                    try:
                        file_path.unlink()
                        deleted_count += 1
                    except Exception as e:
                        print(f"⚠️ 删除文件失败 {file_path}: {e}")

        # 删除结果文件
        for result_type in ["detection", "inversion", "diagnosis"]:
            result_dir = self.upload_dir / "results" / result_type
            if result_dir.exists():
                for file_path in result_dir.glob(f"{mission_id}_*"):
                    try:
                        file_path.unlink()
                        deleted_count += 1
                    except Exception as e:
                        print(f"⚠️ 删除文件失败 {file_path}: {e}")

        manifest_path = self._manifest_path(mission_id)
        if manifest_path.exists():
            try:
                manifest_path.unlink()
                deleted_count += 1
            except Exception as e:
                print(f"⚠️ 删除文件失败 {manifest_path}: {e}")

        return deleted_count

    def get_file_info(self, file_path: str) -> Optional[dict]:
        """
        获取文件信息

        Args:
            file_path: 文件路径

        Returns:
            文件信息字典
        """
        path = Path(file_path)

        if not path.exists():
            return None

        stat = path.stat()

        return {
            "filename": path.name,
            "size": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_ctime),
            "modified_at": datetime.fromtimestamp(stat.st_mtime),
            "extension": path.suffix
        }

    def get_storage_stats(self) -> dict:
        """
        获取存储统计信息

        Returns:
            存储统计字典
        """
        total_size = 0
        file_count = 0

        for file_path in self.upload_dir.rglob("*"):
            if file_path.is_file():
                total_size += file_path.stat().st_size
                file_count += 1

        return {
            "total_files": file_count,
            "total_size_bytes": total_size,
            "total_size_mb": round(total_size / (1024 * 1024), 2),
            "upload_dir": str(self.upload_dir)
        }


# 全局文件服务实例
file_service = FileService()
