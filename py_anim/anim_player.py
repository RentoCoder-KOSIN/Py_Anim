"""
py_anim.anim_player
~~~~~~~~~~~~~~~~~~~~
1エンティティのアニメーション状態を管理する。

使い方::

    from py_anim import AnimSet, AnimPlayer

    # セットアップ（pygame.init() 後）
    anim_set = AnimSet.from_simple_dir("img/", "player", n_frames=2, fps=8)
    player_anim = AnimPlayer(anim_set, action="walk", direction="down")

    # ゲームループ
    dt = clock.tick(60)
    player_anim.update(dt)

    surf = player_anim.surface   # 現在フレームの Surface
    if surf:
        screen.blit(surf, (x, y))

    # 向きの変更
    player_anim.direction = "right"

    # アクション切り替え
    player_anim.play("attack", loop=False)

    # 移動中だけ再生、停止時はidle
    player_anim.set_moving(True)
"""

from __future__ import annotations

import pygame

from .anim_set import AnimSet, ActionConfig


class AnimPlayer:
    """
    1エンティティのアニメーション再生状態を管理するクラス。

    Parameters
    ----------
    anim_set:
        フレーム画像のコレクション。
    action:
        初期アクション名（デフォルト: "walk"）。
    direction:
        初期向き（デフォルト: "down"）。
    """

    def __init__(
        self,
        anim_set: AnimSet,
        action: str    = "walk",
        direction: str = "down",
    ):
        self._set       = anim_set
        self._action    = action
        self._direction = direction

        self._frame_idx  = 0          # 現在のフレームインデックス（0始まり）
        self._elapsed_ms = 0.0        # 現在フレームでの経過時間（ms）
        self._playing    = True       # 再生中かどうか
        cfg0 = anim_set.config(action)
        self._loop       = cfg0.loop if cfg0 is not None else True
        self._finished   = False      # ループなしアニメの完了フラグ

        # 移動フラグ管理（walk/idle 自動切り替え用）
        self._moving     = False
        self._auto_idle  = False      # set_moving() で有効化
        self._idle_action = "idle"

    # ── プロパティ ────────────────────────────────────────────────

    @property
    def action(self) -> str:
        return self._action

    @property
    def direction(self) -> str:
        return self._direction

    @direction.setter
    def direction(self, value: str) -> None:
        """向きを変更する。フレームはリセットしない。"""
        self._direction = value

    @property
    def frame_index(self) -> int:
        return self._frame_idx

    @property
    def finished(self) -> bool:
        """ループなしアニメが最終フレームに達したら True。"""
        return self._finished

    @property
    def is_playing(self) -> bool:
        return self._playing

    @property
    def surface(self) -> pygame.Surface | None:
        """現在フレームの Surface を返す。"""
        cfg = self._set.config(self._action)
        # 向きなしアクションは direction=None で引く
        directional = self._is_directional(cfg)
        return self._set.get(
            self._action,
            self._direction if directional else None,
            self._frame_idx,
        )

    # ── 操作 ─────────────────────────────────────────────────────

    def play(
        self,
        action: str,
        direction: str | None = None,
        loop: bool | None = None,
        reset: bool = True,
    ) -> "AnimPlayer":
        """
        アクションを切り替えて再生する。

        Parameters
        ----------
        action:
            再生するアクション名。
        direction:
            向きを同時に変更する場合は指定。None なら現在向きを維持。
        loop:
            ループするか。None なら ActionConfig の設定を使う。
        reset:
            True なら先頭フレームから再生。False なら現在位置を維持。
        """
        if direction is not None:
            self._direction = direction

        # 同じアクションへの play は reset=False でなければ何もしない
        if action == self._action and not reset:
            return self

        self._action   = action
        self._finished = False
        self._playing  = True

        cfg = self._set.config(action)
        if loop is not None:
            self._loop = loop
        elif cfg is not None:
            self._loop = cfg.loop
        else:
            self._loop = True

        if reset:
            self._frame_idx  = 0
            self._elapsed_ms = 0.0

        return self

    def stop(self) -> "AnimPlayer":
        """アニメを停止する（フレームは維持）。"""
        self._playing = False
        return self

    def resume(self) -> "AnimPlayer":
        """停止したアニメを再開する。"""
        self._playing = True
        return self

    def reset(self) -> "AnimPlayer":
        """先頭フレームに戻す。"""
        self._frame_idx  = 0
        self._elapsed_ms = 0.0
        self._finished   = False
        return self

    def set_direction(self, direction: str) -> "AnimPlayer":
        """向きを変更する（メソッドチェーン用）。"""
        self._direction = direction
        return self

    def set_moving(
        self,
        moving: bool,
        walk_action: str = "walk",
        idle_action: str = "idle",
    ) -> "AnimPlayer":
        """
        移動フラグを設定する。

        walk_action と idle_action を AnimSet が持っていれば、
        移動中は walk、停止中は idle を自動で切り替える。
        どちらかが存在しない場合は自動切り替えをしない。

        Parameters
        ----------
        moving:
            True = 移動中、False = 停止中。
        walk_action:
            移動中に再生するアクション名。
        idle_action:
            停止中に再生するアクション名。
        """
        self._moving = moving
        has_walk = self._set.has_action(walk_action)
        has_idle = self._set.has_action(idle_action)

        if has_walk and has_idle:
            target = walk_action if moving else idle_action
            if self._action != target:
                self.play(target, reset=False)
        elif has_walk:
            # idle がない場合: 停止時は先頭フレームで止める
            if moving:
                if self._action != walk_action:
                    self.play(walk_action)
                else:
                    self.resume()
            else:
                self._frame_idx = 0
                self.stop()
        return self

    # ── 更新 ─────────────────────────────────────────────────────

    def update(self, dt_ms: float) -> "AnimPlayer":
        """
        毎フレーム呼ぶ。dt_ms に基づいてフレームを進める。

        Parameters
        ----------
        dt_ms:
            前フレームからの経過時間（ミリ秒）。
        """
        if not self._playing or self._finished:
            return self

        cfg = self._set.config(self._action)
        if cfg is None or cfg.frames <= 1:
            return self

        frame_duration_ms = 1000.0 / max(cfg.fps, 0.1)
        self._elapsed_ms += dt_ms

        while self._elapsed_ms >= frame_duration_ms:
            self._elapsed_ms -= frame_duration_ms
            self._frame_idx  += 1

            if self._frame_idx >= cfg.frames:
                if self._loop:
                    self._frame_idx = 0
                    break   # ループ先頭に戻ったら次の tick へ
                else:
                    self._frame_idx = cfg.frames - 1
                    self._finished  = True
                    self._playing   = False
                    break

        return self

    # ── 内部 ─────────────────────────────────────────────────────

    def _is_directional(self, cfg: ActionConfig | None) -> bool:
        """向き情報を使うかどうかを判定する（direction=None キーが存在すれば非方向）。"""
        # (action, None, 0) があれば向きなしアクション
        if self._set.get(self._action, None, 0) is not None:
            # direction ありキーも存在するか確認
            if self._set.get(self._action, self._direction, 0) is None:
                return False
        return True

    # ── デバッグ ─────────────────────────────────────────────────

    def __repr__(self) -> str:
        return (
            f"AnimPlayer(action={self._action!r}, "
            f"direction={self._direction!r}, "
            f"frame={self._frame_idx}, "
            f"playing={self._playing})"
        )
