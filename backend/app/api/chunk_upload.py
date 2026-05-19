"""
分片上传API - 支持大文件断点续传
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends, Form
from pathlib import Path
import shutil
import hashlib
from typing import Optional
from ..core.security import get_current_user

router = APIRouter(prefix="/upload", tags=["upload"])

# 分片临时目录
CHUNK_DIR = Path("uploads/chunks")
CHUNK_DIR.mkdir(parents=True, exist_ok=True)

# 最终文件目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("/chunk")
async def upload_chunk(
    file: UploadFile = File(...),
    chunk_index: int = Form(...),
    total_chunks: int = Form(...),
    file_hash: str = Form(...),
    filename: str = Form(...),
    current_user: dict = Depends(get_current_user)
):
    """
    上传文件分片

    Args:
        file: 分片文件
        chunk_index: 当前分片索引（从0开始）
        total_chunks: 总分片数
        file_hash: 文件MD5哈希（用于标识文件）
        filename: 原始文件名
    """
    # 创建文件专属目录
    file_chunk_dir = CHUNK_DIR / file_hash
    file_chunk_dir.mkdir(exist_ok=True)

    # 保存分片
    chunk_path = file_chunk_dir / f"chunk_{chunk_index}"
    try:
        with chunk_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"分片保存失败: {str(e)}")

    # 检查是否所有分片都已上传
    uploaded_chunks = list(file_chunk_dir.glob("chunk_*"))

    return {
        "chunk_index": chunk_index,
        "uploaded": len(uploaded_chunks),
        "total": total_chunks,
        "completed": len(uploaded_chunks) == total_chunks
    }


@router.post("/merge")
async def merge_chunks(
    file_hash: str = Form(...),
    filename: str = Form(...),
    total_chunks: int = Form(...),
    current_user: dict = Depends(get_current_user)
):
    """
    合并文件分片
    """
    file_chunk_dir = CHUNK_DIR / file_hash

    if not file_chunk_dir.exists():
        raise HTTPException(status_code=404, detail="分片目录不存在")

    # 检查所有分片是否存在
    for i in range(total_chunks):
        chunk_path = file_chunk_dir / f"chunk_{i}"
        if not chunk_path.exists():
            raise HTTPException(
                status_code=400,
                detail=f"分片 {i} 缺失，请重新上传"
            )

    # 合并文件
    file_ext = Path(filename).suffix
    final_path = UPLOAD_DIR / f"{file_hash}{file_ext}"

    try:
        with final_path.open("wb") as final_file:
            for i in range(total_chunks):
                chunk_path = file_chunk_dir / f"chunk_{i}"
                with chunk_path.open("rb") as chunk_file:
                    shutil.copyfileobj(chunk_file, final_file)

        # 删除分片目录
        shutil.rmtree(file_chunk_dir)

        return {
            "filename": filename,
            "file_path": str(final_path),
            "size": final_path.stat().st_size,
            "message": "文件合并成功"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"文件合并失败: {str(e)}")


@router.get("/check/{file_hash}")
async def check_uploaded_chunks(
    file_hash: str,
    current_user: dict = Depends(get_current_user)
):
    """
    检查已上传的分片
    """
    file_chunk_dir = CHUNK_DIR / file_hash

    if not file_chunk_dir.exists():
        return {
            "uploaded_chunks": [],
            "count": 0
        }

    uploaded_chunks = []
    for chunk_path in file_chunk_dir.glob("chunk_*"):
        chunk_index = int(chunk_path.name.split("_")[1])
        uploaded_chunks.append(chunk_index)

    return {
        "uploaded_chunks": sorted(uploaded_chunks),
        "count": len(uploaded_chunks)
    }


@router.delete("/cancel/{file_hash}")
async def cancel_upload(
    file_hash: str,
    current_user: dict = Depends(get_current_user)
):
    """
    取消上传，删除已上传的分片
    """
    file_chunk_dir = CHUNK_DIR / file_hash

    if file_chunk_dir.exists():
        shutil.rmtree(file_chunk_dir)
        return {"message": "上传已取消，分片已删除"}

    return {"message": "没有找到相关分片"}
