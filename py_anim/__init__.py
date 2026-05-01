"""
py_anim  –  pygame 向けスプライトアニメーションライブラリ

基本的な使い方（シンプル歩行アニメ）::

    from py_anim import AnimSet, AnimPlayer

    # ── セットアップ（pygame.init() 後）──────────────────────────
    # img/player_down1.png, player_down2.png ... を自動検索
    anim_set = AnimSet.from_simple_dir(
        img_dir  = "img/",
        prefix   = "player",
        n_frames = 2,
        fps      = 8,
        size     = (40, 40),
        fallback_path = "img/player.png",
    )
    player_anim = AnimPlayer(anim_set, action="walk", direction="down")

    # ── ゲームループ ─────────────────────────────────────────────
    dt = clock.tick(60)

    # 向き更新
    player_anim.direction = "right"

    # 移動フラグで walk/idle を自動切り替え（idle 画像がある場合）
    player_anim.set_moving(is_moving)

    # フレーム進める
    player_anim.update(dt)

    # 描画
    surf = player_anim.surface
    if surf:
        screen.blit(surf, (sx, sy))

複数アクション対応（walk/idle/attack）::

    anim_set = AnimSet.from_dir(
        img_dir    = "img/",
        prefix     = "hero",
        size       = (40, 40),
        directions = ("down", "up", "left", "right"),
        actions    = {
            "walk":   {"frames": 4, "fps": 10, "directional": True},
            "idle":   {"frames": 2, "fps": 4,  "directional": True},
            "attack": {"frames": 3, "fps": 14, "directional": True,  "loop": False},
        },
        fallback_path = "img/hero.png",
    )

    hero_anim = AnimPlayer(anim_set, action="idle", direction="down")

    # 攻撃アニメを1回だけ再生（完了後に idle へ）
    hero_anim.play("attack", loop=False)
    if hero_anim.finished:
        hero_anim.play("idle")
"""

from .anim_set    import AnimSet, ActionConfig
from .anim_player import AnimPlayer

__all__ = [
    "AnimSet",
    "ActionConfig",
    "AnimPlayer",
]

__version__ = "1.0.0"
__author__  = "RentoCoder-KOSIN"
