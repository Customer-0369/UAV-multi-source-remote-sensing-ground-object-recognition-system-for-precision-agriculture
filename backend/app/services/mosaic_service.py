"""
图像拼接服务

保留 Agriculture-Vision-2021 数据集场地拼接能力，同时提供当前任务上传图像的拼接能力。
任务级拼接优先使用 CSV 元数据中的坐标；缺少 CSV 时尝试解析上传原始文件名中的坐标，最后降级为按上传顺序的网格预览拼接。
"""

import base64
import csv
import io
import json
import math
import re
from pathlib import Path
from typing import Dict, List, Optional

from PIL import Image

from app.services.file_service import file_service


DATASET_BASE = Path(r"E:\AWS\Agriculture-Vision-2021")
MOSAIC_CACHE_DIR = Path(r"E:\Graduation project\backend\static\mosaics")
TASK_MOSAIC_CACHE_DIR = MOSAIC_CACHE_DIR / "tasks"
TILE_SIZE = 512


class MosaicService:
    def __init__(self):
        MOSAIC_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        TASK_MOSAIC_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        self._site_cache: Optional[Dict] = None

    # ------------------------------------------------------------------
    # 公开接口
    # ------------------------------------------------------------------

    def list_sites(self, split: str = "train") -> List[Dict]:
        """
        列出指定split中所有场地及其基本信息
        split: train / val / test
        """
        split_dir = DATASET_BASE / split / "images" / "rgb"
        if not split_dir.exists():
            return []

        sites: Dict[str, Dict] = {}
        pattern = re.compile(r"^(.+?)_(\d+)-(\d+)-(\d+)-(\d+)\.jpg$")

        for f in split_dir.iterdir():
            m = pattern.match(f.name)
            if not m:
                continue
            site_id, x1, y1, x2, y2 = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
            if site_id not in sites:
                sites[site_id] = {
                    "site_id": site_id,
                    "split": split,
                    "tile_count": 0,
                    "canvas_width": 0,
                    "canvas_height": 0,
                    "has_mosaic": (MOSAIC_CACHE_DIR / f"{split}_{site_id}.png").exists()
                }
            info = sites[site_id]
            info["tile_count"] += 1
            info["canvas_width"] = max(info["canvas_width"], x2)
            info["canvas_height"] = max(info["canvas_height"], y2)

        result = sorted(sites.values(), key=lambda s: s["tile_count"], reverse=True)
        return result

    def build_mosaic(
        self,
        site_id: str,
        split: str = "train",
        mode: str = "rgb",
        max_tiles: int = 200
    ) -> Dict:
        """
        为指定 Agriculture-Vision 场地构建拼接图像，返回 base64 PNG 和元信息。
        """
        cache_path = MOSAIC_CACHE_DIR / f"{split}_{site_id}_{mode}.png"
        meta_path = MOSAIC_CACHE_DIR / f"{split}_{site_id}_{mode}.json"

        if cache_path.exists() and meta_path.exists():
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            meta["image_b64"] = self._image_to_base64(cache_path)
            meta["from_cache"] = True
            return meta

        tiles = self._scan_tiles(site_id, split, mode)
        if not tiles:
            return {"error": f"未找到场地 {site_id} 的图像切片（split={split}, mode={mode}）"}

        if len(tiles) > max_tiles:
            tiles = tiles[:max_tiles]

        result = self._render_tiles(tiles)
        result.update({
            "site_id": site_id,
            "split": split,
            "mode": mode,
            "from_cache": False
        })

        result["canvas"].save(str(cache_path), format="PNG", optimize=True)
        meta = {k: v for k, v in result.items() if k not in {"canvas", "image_b64"}}
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)

        result["image_b64"] = self._canvas_to_base64(result["canvas"])
        del result["canvas"]
        return result

    def build_task_mosaic(
        self,
        mission_id: str,
        mode: str = "rgb",
        position_source: str = "auto",
        max_tiles: int = 200,
        force_rebuild: bool = False
    ) -> Dict:
        """为当前任务上传图像构建拼接图。"""
        if mode not in {"rgb", "nir"}:
            return {"error": "mode 仅支持 rgb 或 nir"}
        if position_source not in {"auto", "csv_metadata", "filename_coords", "upload_order_grid"}:
            return {"error": "position_source 参数无效"}

        cache_path = TASK_MOSAIC_CACHE_DIR / f"task_{mission_id}_{mode}_{position_source}.png"
        meta_path = TASK_MOSAIC_CACHE_DIR / f"task_{mission_id}_{mode}_{position_source}.json"
        image_paths = file_service.get_mission_files(mission_id, mode)
        if not image_paths:
            return {"error": f"未找到任务 {mission_id} 的 {mode.upper()} 图像，请先上传图像"}

        if len(image_paths) > max_tiles:
            image_paths = image_paths[:max_tiles]

        csv_paths = file_service.get_mission_files(mission_id, "csv")
        if not force_rebuild and cache_path.exists() and meta_path.exists():
            with open(meta_path, "r", encoding="utf-8") as f:
                meta = json.load(f)
            meta["image_b64"] = self._image_to_base64(cache_path)
            meta["from_cache"] = True
            return meta

        warnings: List[str] = []
        tiles = []
        resolved_source = position_source

        if position_source in {"auto", "csv_metadata"} and csv_paths:
            tiles = self._tiles_from_csv(image_paths, csv_paths[0])
            if tiles:
                resolved_source = "csv_metadata"
            else:
                warnings.append("CSV 元数据未能匹配有效坐标，已继续尝试解析原始文件名坐标。")

        if not tiles and position_source in {"auto", "filename_coords"}:
            file_records = file_service.get_mission_file_records(mission_id, mode)
            tiles = self._tiles_from_original_filenames(file_records)
            if tiles:
                resolved_source = "filename_coords"
            else:
                warnings.append("原始文件名中未解析到 Agriculture-Vision 坐标，已改为按上传顺序生成预览拼接。")

        if not tiles:
            tiles = self._tiles_from_upload_order(image_paths)
            resolved_source = "upload_order_grid"
            if position_source == "upload_order_grid":
                warnings.append("当前拼接方式为手动选择的上传顺序预览图，不代表真实空间位置。")
            else:
                warnings.append("当前拼接为按上传顺序生成的预览图，不代表真实空间位置。")

        result = self._render_tiles(tiles)
        result.update({
            "mission_id": mission_id,
            "mode": mode,
            "position_source": resolved_source,
            "warnings": warnings,
            "from_cache": False
        })

        result["canvas"].save(str(cache_path), format="PNG", optimize=True)
        meta = {k: v for k, v in result.items() if k not in {"canvas", "image_b64"}}
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False)

        result["image_b64"] = self._canvas_to_base64(result["canvas"])
        del result["canvas"]
        return result

    def get_site_tiles_info(self, site_id: str, split: str = "train") -> Dict:
        """返回场地的切片位置信息（供前端绘制网格参考）"""
        tiles = self._scan_tiles(site_id, split, "rgb")
        if not tiles:
            return {"error": "未找到切片"}

        canvas_w = max(t["x2"] for t in tiles)
        canvas_h = max(t["y2"] for t in tiles)

        return {
            "site_id": site_id,
            "tile_count": len(tiles),
            "canvas_width": canvas_w,
            "canvas_height": canvas_h,
            "tiles": [
                {"x1": t["x1"], "y1": t["y1"], "x2": t["x2"], "y2": t["y2"]}
                for t in tiles[:500]
            ]
        }

    def clear_cache(self, site_id: Optional[str] = None, split: str = "train"):
        """清除缓存"""
        if site_id:
            for f in MOSAIC_CACHE_DIR.glob(f"{split}_{site_id}_*"):
                f.unlink(missing_ok=True)
        else:
            for f in MOSAIC_CACHE_DIR.iterdir():
                if f.is_file():
                    f.unlink(missing_ok=True)

    # ------------------------------------------------------------------
    # 内部方法
    # ------------------------------------------------------------------

    def _scan_tiles(self, site_id: str, split: str, mode: str) -> List[Dict]:
        """扫描并解析某场地的所有切片文件"""
        if mode == "nir":
            img_dir = DATASET_BASE / split / "images" / "nir"
            ext = ".png"
        else:
            img_dir = DATASET_BASE / split / "images" / "rgb"
            ext = ".jpg"

        if not img_dir.exists():
            return []

        pattern = re.compile(rf"^{re.escape(site_id)}_(\d+)-(\d+)-(\d+)-(\d+){re.escape(ext)}$")
        tiles = []
        for f in img_dir.iterdir():
            m = pattern.match(f.name)
            if m:
                tiles.append({
                    "path": str(f),
                    "x1": int(m.group(1)),
                    "y1": int(m.group(2)),
                    "x2": int(m.group(3)),
                    "y2": int(m.group(4)),
                })
        tiles.sort(key=lambda t: (t["y1"], t["x1"]))
        return tiles

    def _tiles_from_csv(self, image_paths: List[str], csv_path: str) -> List[Dict]:
        path_map = {Path(p).name: p for p in image_paths}
        path_list = list(image_paths)
        tiles = []

        try:
            with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                if not reader.fieldnames:
                    return []
                fields = {name.lower().strip(): name for name in reader.fieldnames}
                filename_key = self._first_existing(fields, ["filename", "file", "name", "image", "image_name", "path"])
                x1_key = self._first_existing(fields, ["x1", "left", "xmin", "col", "x"])
                y1_key = self._first_existing(fields, ["y1", "top", "ymin", "row", "y"])
                x2_key = self._first_existing(fields, ["x2", "right", "xmax"])
                y2_key = self._first_existing(fields, ["y2", "bottom", "ymax"])
                width_key = self._first_existing(fields, ["width", "w"])
                height_key = self._first_existing(fields, ["height", "h"])

                for index, row in enumerate(reader):
                    image_path = self._match_csv_image(row, filename_key, path_map, path_list, index)
                    if not image_path or not x1_key or not y1_key:
                        continue

                    x1 = self._to_int(row.get(x1_key))
                    y1 = self._to_int(row.get(y1_key))
                    if x1 is None or y1 is None:
                        continue

                    x2 = self._to_int(row.get(x2_key)) if x2_key else None
                    y2 = self._to_int(row.get(y2_key)) if y2_key else None
                    if x2 is None or y2 is None:
                        width = self._to_int(row.get(width_key)) if width_key else None
                        height = self._to_int(row.get(height_key)) if height_key else None
                        if width is None or height is None:
                            width, height = self._read_image_size(image_path)
                        x2 = x1 + width
                        y2 = y1 + height

                    if x2 > x1 and y2 > y1:
                        tiles.append({"path": image_path, "x1": x1, "y1": y1, "x2": x2, "y2": y2})
        except Exception:
            return []

        tiles.sort(key=lambda t: (t["y1"], t["x1"]))
        return tiles

    def _tiles_from_original_filenames(self, file_records: List[Dict]) -> List[Dict]:
        pattern = re.compile(r"^(.+?)_(\d+)-(\d+)-(\d+)-(\d+)\.(jpg|jpeg|png|tif|tiff)$", re.IGNORECASE)
        tiles = []

        for record in file_records:
            original_filename = str(record.get("original_filename") or record.get("saved_filename") or "")
            m = pattern.match(Path(original_filename).name)
            if not m:
                continue

            x1, y1, x2, y2 = int(m.group(2)), int(m.group(3)), int(m.group(4)), int(m.group(5))
            saved_path = record.get("saved_path")
            if saved_path and x2 > x1 and y2 > y1:
                tiles.append({"path": saved_path, "x1": x1, "y1": y1, "x2": x2, "y2": y2})

        tiles.sort(key=lambda t: (t["y1"], t["x1"]))
        return tiles

    def _tiles_from_upload_order(self, image_paths: List[str]) -> List[Dict]:
        if not image_paths:
            return []

        cols = max(1, math.ceil(math.sqrt(len(image_paths))))
        tile_w, tile_h = self._read_image_size(image_paths[0])
        tiles = []
        for index, image_path in enumerate(image_paths):
            row = index // cols
            col = index % cols
            tiles.append({
                "path": image_path,
                "x1": col * tile_w,
                "y1": row * tile_h,
                "x2": (col + 1) * tile_w,
                "y2": (row + 1) * tile_h,
            })
        return tiles

    def _render_tiles(self, tiles: List[Dict]) -> Dict:
        min_x = min(t["x1"] for t in tiles)
        min_y = min(t["y1"] for t in tiles)
        max_x = max(t["x2"] for t in tiles)
        max_y = max(t["y2"] for t in tiles)
        canvas_w = max_x - min_x
        canvas_h = max_y - min_y

        scale = 1.0
        max_canvas = 4096
        if canvas_w > max_canvas or canvas_h > max_canvas:
            scale = max_canvas / max(canvas_w, canvas_h)

        out_w = max(1, int(canvas_w * scale))
        out_h = max(1, int(canvas_h * scale))
        canvas = Image.new("RGB", (out_w, out_h), color=(30, 30, 30))

        placed = 0
        for tile in tiles:
            try:
                img = Image.open(tile["path"]).convert("RGB")
                px = int((tile["x1"] - min_x) * scale)
                py = int((tile["y1"] - min_y) * scale)
                tw = int((tile["x2"] - tile["x1"]) * scale)
                th = int((tile["y2"] - tile["y1"]) * scale)
                if tw > 0 and th > 0:
                    img = img.resize((tw, th), Image.LANCZOS)
                    canvas.paste(img, (px, py))
                    placed += 1
            except Exception:
                continue

        return {
            "tile_count": len(tiles),
            "placed_count": placed,
            "canvas_width": out_w,
            "canvas_height": out_h,
            "original_width": canvas_w,
            "original_height": canvas_h,
            "scale": scale,
            "coordinate_bounds": {
                "min_x": min_x,
                "min_y": min_y,
                "max_x": max_x,
                "max_y": max_y
            },
            "canvas": canvas
        }

    def _first_existing(self, fields: Dict[str, str], candidates: List[str]) -> Optional[str]:
        for candidate in candidates:
            if candidate in fields:
                return fields[candidate]
        return None

    def _match_csv_image(
        self,
        row: Dict,
        filename_key: Optional[str],
        path_map: Dict[str, str],
        path_list: List[str],
        index: int
    ) -> Optional[str]:
        if filename_key:
            raw_name = str(row.get(filename_key) or "").strip()
            name = Path(raw_name).name
            if name in path_map:
                return path_map[name]
            for saved_name, saved_path in path_map.items():
                if name and (name in saved_name or saved_name in name):
                    return saved_path
        if index < len(path_list):
            return path_list[index]
        return None

    def _read_image_size(self, image_path: str) -> tuple[int, int]:
        with Image.open(image_path) as img:
            return img.size

    def _to_int(self, value) -> Optional[int]:
        try:
            if value is None or value == "":
                return None
            return int(float(value))
        except (TypeError, ValueError):
            return None

    def _image_to_base64(self, image_path: Path) -> str:
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode()

    def _canvas_to_base64(self, canvas: Image.Image) -> str:
        buf = io.BytesIO()
        canvas.save(buf, format="PNG")
        return base64.b64encode(buf.getvalue()).decode()


mosaic_service = MosaicService()
