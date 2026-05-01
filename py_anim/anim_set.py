"""
py_anim.anim_set
~~~~~~~~~~~~~~~~
画像ファイル群からアニメーションフレームを読み込む。

命名規則（デフォルト）::

    player_down1.png   →  action="walk", direction="down",  frame=1
    player_down2.png   →  action="walk", direction="down",  frame=2
    player_idle.png    →  action="idle", direction=None,     frame=1
    player_attack1.png →  action="attack", direction=None,  frame=1

キー体系::

    (action, direction, frame_index)
    例: ("walk", "down", 0), ("idle", None, 0)

使い方::

    anim_set = AnimSet.from_dir(
        img_dir    = "img/",
        prefix     = "player",
        size       = (40, 40),
        directions = ("down", "up", "left", "right"),
        actions    = {
            "walk":   {"frames": 2, "fps": 8},
            "idle":   {"frames": 1, "fps": 4},
            "attack": {"frames": 3, "fps": 12},
        },
    )
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Sequence

import pygame


# ──────────────────────────────────────────────────────────────
#  内部型
# ──────────────────────────────────────────────────────────────

AnimKey = tuple[str, str | None, int]   # (action, direction_or_None, frame_index)


@dataclass
class ActionConfig:
    """1アクション分の設定。"""
    frames: int         # フレーム枚数
    fps: float          # 再生速度（フレーム/秒）
    loop: bool = True   # ループするか


# ──────────────────────────────────────────────────────────────
#  AnimSet
# ──────────────────────────────────────────────────────────────

class AnimSet:
    """
    1エンティティ分のアニメーション画像コレクション。

    Parameters
    ----------
    surfaces:
        ``(action, direction, frame_index) → pygame.Surface`` の辞書。
    action_configs:
        各アクションの設定（fps, frames, loop）。
    directions:
        このセットが持つ向きの一覧。
    fallback:
        フレームが見つからないときに使う Surface（None なら描画スキップ）。
    """

    def __init__(
        self,
        surfaces: dict[AnimKey, pygame.Surface],
        action_configs: dict[str, ActionConfig],
        directions: Sequence[str],
        fallback: pygame.Surface | None = None,
    ):
        self._surfaces      = surfaces
        self._configs       = action_configs
        self._directions    = list(directions)
        self._fallback      = fallback

    # ── 取得 ─────────────────────────────────────────────────────

    def get(
        self,
        action: str,
        direction: str | None,
        frame_index: int,
    ) -> pygame.Surface | None:
        """
        指定したアクション・向き・フレームの Surface を返す。

        向きなしアクション（idle 等）は ``direction=None`` で引く。
        見つからない場合は fallback → None の順で返す。

        Parameters
        ----------
        action:
            アクション名（"walk", "idle", "attack" など）。
        direction:
            向き（"down"/"up"/"left"/"right" など）。
            向きを持たないアクションは ``None``。
        frame_index:
            0 始まりのフレームインデックス。
        """
        key = (action, direction, frame_index)
        if key in self._surfaces:
            return self._surfaces[key]
        # direction を None にして再検索（方向なしフォールバック）
        key_nodir = (action, None, frame_index)
        if key_nodir in self._surfaces:
            return self._surfaces[key_nodir]
        return self._fallback

    def config(self, action: str) -> ActionConfig | None:
        """アクション設定を返す。存在しなければ None。"""
        return self._configs.get(action)

    def has_action(self, action: str) -> bool:
        return action in self._configs

    def has_direction(self, direction: str) -> bool:
        return direction in self._directions

    @property
    def actions(self) -> list[str]:
        return list(self._configs.keys())

    @property
    def directions(self) -> list[str]:
        return list(self._directions)

    # ── ファクトリ ───────────────────────────────────────────────

    @classmethod
    def from_dir(
        cls,
        img_dir: str,
        prefix: str,
        actions: dict[str, dict],
        directions: Sequence[str] = ("down", "up", "left", "right"),
        size: tuple[int, int] | None = None,
        fallback_path: str | None = None,
    ) -> "AnimSet":
        """
        画像ディレクトリとアクション設定から AnimSet を構築する。

        ファイル命名規則::

            # 向きあり（walk など）
            {prefix}_{action}_{direction}{n}.png
            例: player_walk_down1.png

            # 向きなし（idle/attack など）→ directions=() で指定
            {prefix}_{action}{n}.png
            例: player_idle1.png  /  player_attack2.png

        Parameters
        ----------
        img_dir:
            画像ファイルが置かれているディレクトリ。
        prefix:
            ファイル名の先頭文字列（"player", "slime" など）。
        actions:
            アクション定義の辞書。::

                {
                  "walk":   {"frames": 2, "fps": 8, "directional": True},
                  "idle":   {"frames": 1, "fps": 4, "directional": False},
                  "attack": {"frames": 3, "fps": 12, "directional": False},
                }

            ``directional`` が True（デフォルト）なら向きつきで探す。
        directions:
            向きの一覧。``directional=True`` のアクションに使う。
        size:
            (width, height) でリサイズ。None なら元サイズ。
        fallback_path:
            フレームが存在しないときのフォールバック画像パス。

        Returns
        -------
        AnimSet
        """
        surfaces: dict[AnimKey, pygame.Surface] = {}
        configs:  dict[str, ActionConfig]       = {}

        fallback: pygame.Surface | None = None
        if fallback_path and os.path.exists(fallback_path):
            fallback = cls._load(fallback_path, size)

        for action, cfg in actions.items():
            n_frames    = int(cfg.get("frames", 1))
            fps         = float(cfg.get("fps", 8))
            loop        = bool(cfg.get("loop", True))
            directional = bool(cfg.get("directional", True))
            configs[action] = ActionConfig(frames=n_frames, fps=fps, loop=loop)

            if directional:
                for direction in directions:
                    for i in range(n_frames):
                        fn = f"{prefix}_{action}_{direction}{i+1}.png"
                        path = os.path.join(img_dir, fn)
                        surf = cls._load(path, size)
                        if surf is not None:
                            surfaces[(action, direction, i)] = surf
            else:
                for i in range(n_frames):
                    fn = f"{prefix}_{action}{i+1}.png"
                    path = os.path.join(img_dir, fn)
                    surf = cls._load(path, size)
                    if surf is not None:
                        surfaces[(action, None, i)] = surf

        return cls(
            surfaces       = surfaces,
            action_configs = configs,
            directions     = list(directions),
            fallback       = fallback,
        )

    @classmethod
    def from_simple_dir(
        cls,
        img_dir: str,
        prefix: str,
        n_frames: int = 2,
        fps: float = 8.0,
        directions: Sequence[str] = ("down", "up", "left", "right"),
        size: tuple[int, int] | None = None,
        fallback_path: str | None = None,
    ) -> "AnimSet":
        """
        シンプルな歩行アニメのみの AnimSet を構築する簡易ファクトリ。

        ファイル命名規則（旧形式との互換）::

            {prefix}_{direction}{n}.png
            例: player_down1.png / player_down2.png

        Parameters
        ----------
        img_dir:
            画像ディレクトリ。
        prefix:
            ファイル名プレフィックス。
        n_frames:
            1方向あたりのフレーム枚数。
        fps:
            アニメ再生速度。
        directions:
            向きの一覧。
        size:
            リサイズサイズ。None なら元サイズ。
        fallback_path:
            フレームが存在しないときのフォールバック画像パス。
        """
        surfaces: dict[AnimKey, pygame.Surface] = {}

        fallback: pygame.Surface | None = None
        if fallback_path and os.path.exists(fallback_path):
            fallback = cls._load(fallback_path, size)

        for direction in directions:
            for i in range(n_frames):
                fn   = f"{prefix}_{direction}{i+1}.png"
                path = os.path.join(img_dir, fn)
                surf = cls._load(path, size)
                if surf is not None:
                    surfaces[("walk", direction, i)] = surf

        configs = {"walk": ActionConfig(frames=n_frames, fps=fps, loop=True)}

        return cls(
            surfaces       = surfaces,
            action_configs = configs,
            directions     = list(directions),
            fallback       = fallback,
        )

    # ── 内部 ─────────────────────────────────────────────────────

    @staticmethod
    def _load(path: str, size: tuple[int, int] | None) -> pygame.Surface | None:
        """画像をロード。失敗したら None を返す。"""
        if not os.path.exists(path):
            return None
        try:
            img = pygame.image.load(path).convert_alpha()
            if size:
                img = pygame.transform.smoothscale(img, size)
            return img
        except Exception:
            return None

    # ── デバッグ ─────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"AnimSet(actions={self.actions}, "
            f"directions={self._directions}, "
            f"surfaces={len(self._surfaces)})"
        )
