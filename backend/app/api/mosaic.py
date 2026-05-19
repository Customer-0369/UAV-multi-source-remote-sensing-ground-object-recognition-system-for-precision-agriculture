"""
场地图像拼接 API 路由
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.services.mosaic_service import mosaic_service
from pathlib import Path

router = APIRouter()

MOSAIC_CACHE_DIR = Path(r"E:\Graduation project\backend\static\mosaics")

@router.post("/task/{mission_id}/build")
async def build_task_mosaic(
    mission_id: str,
    mode: str = "rgb",
    max_tiles: int = 200,
    position_source: str = "auto",
    force_rebuild: bool = False
):
    """
    构建当前任务上传图像的拼接结果。
    - mission_id: 任务ID
    - mode: rgb / nir
    - max_tiles: 最多处理切片数
    - position_source: auto / csv_metadata / filename_coords / upload_order_grid
    - force_rebuild: 是否忽略缓存重新生成
    """
    try:
        result = mosaic_service.build_task_mosaic(
            mission_id=mission_id,
            mode=mode,
            max_tiles=max_tiles,
            position_source=position_source,
            force_rebuild=force_rebuild
        )
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return {"code": 200, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"任务拼接失败: {str(e)}")


@router.get("/sites")
async def list_sites(split: str = "train"):
    """
    获取指定 split 下所有场地列表
    split: train / val / test
    """
    try:
        sites = mosaic_service.list_sites(split=split)
        return {
            "code": 200,
            "data": {
                "split": split,
                "total": len(sites),
                "sites": sites
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取场地列表失败: {str(e)}")


@router.post("/build/{site_id}")
async def build_mosaic(
    site_id: str,
    split: str = "train",
    mode: str = "rgb",
    max_tiles: int = 200
):
    """
    构建指定场地的拼接图像
    - site_id: 场地ID（如 11IE4DKTR）
    - split: train / val / test
    - mode: rgb / nir
    - max_tiles: 最多处理切片数（控制内存）
    """
    try:
        result = mosaic_service.build_mosaic(
            site_id=site_id,
            split=split,
            mode=mode,
            max_tiles=max_tiles
        )
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return {
            "code": 200,
            "data": result
        }
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"拼接失败: {str(e)}")


@router.get("/image/{split}/{site_id}")
async def get_mosaic_image(site_id: str, split: str, mode: str = "rgb"):
    """
    直接返回拼接图像文件（PNG）
    """
    cache_path = MOSAIC_CACHE_DIR / f"{split}_{site_id}_{mode}.png"
    if not cache_path.exists():
        raise HTTPException(status_code=404, detail="拼接图像不存在，请先调用 /build 接口生成")
    return FileResponse(str(cache_path), media_type="image/png")


@router.get("/tiles/{site_id}")
async def get_tiles_info(site_id: str, split: str = "train"):
    """
    获取场地切片的位置分布信息（供前端参考）
    """
    try:
        result = mosaic_service.get_site_tiles_info(site_id=site_id, split=split)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return {"code": 200, "data": result}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/cache/{site_id}")
async def clear_cache(site_id: str, split: str = "train"):
    """清除指定场地的拼接缓存"""
    mosaic_service.clear_cache(site_id=site_id, split=split)
    return {"code": 200, "message": f"已清除场地 {site_id} 的缓存"}


@router.delete("/cache")
async def clear_all_cache():
    """清除所有拼接缓存"""
    mosaic_service.clear_cache()
    return {"code": 200, "message": "已清除所有拼接缓存"}
