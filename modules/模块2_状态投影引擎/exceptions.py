# -*- coding: utf-8 -*-
"""U2 状态投影引擎——异常类型。

与 public/interface_stub/U2_state_projection.pyi 声明完全一致（3 个异常类），
仅承载语义，不含额外逻辑。所有与投影状态相关的失败均从本模块抛出，
供上层（U0 事件流驱动、查询方）按异常类型分流处理。
"""


class ProjectorRegistrationError(Exception):
    """投影器注册失败（重名/类型不合法）。

    触发场景：
    - 同名投影器（name 属性或类名相同）二次注册
    - 注册对象缺少可调用的 consume 方法，不满足 Projector 协议
    """


class CheckpointNotFoundError(Exception):
    """历史重建目标 checkpoint 不存在。

    触发场景（S2 填肉后生效）：
    - rebuild_history(checkpoint_ref) 的目标 checkpoint 从未被投影
    - 投影器视图内不存在该 checkpoint 的任一历史事件
    """


class ProjectionNotReadyError(Exception):
    """状态断面尚未就绪（投影器未注册或事件流未消费到位）。

    触发场景：
    - S1 骨架阶段：query_current_cross_section / rebuild_history 被调用，
      此时尚无断面投影与历史重建实现，统一抛出本异常
    - S2 填肉后：投影器未注册或事件流尚未消费到首个断面
    """
