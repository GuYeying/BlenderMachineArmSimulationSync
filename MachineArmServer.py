# SPDX-FileCopyrightText: 2026 GuYeying
# SPDX-License-Identifier: CC-BY-NC-4.0
# 项目名称：BlenderMachineArmSimulationSynchronization
# 说明：本代码属于上述项目的一部分，遵循 CC BY-NC 4.0 协议
# 允许非商用修改、分发，但必须保留原作者署名，禁止用于商业目的
# GitHub: https://github.com/GuYeying
# WeChat: _227992599126143
__author__ = "GuYeying"
import socket
import json
import time
from typing import Dict, List

from hal.arm.driver import ArmDriver
from configs import ArmConfig



serial_port = "COM7"
UDP_IP   = "127.0.0.1"
UDP_PORT = 91


def map_blender_list_to_real(blender_angles: List[float]) -> Dict[str, float]:
    """
    输入：Blender 发来的角度列表 [从头到爪子 6个值]
    输出：机械臂驱动需要的字典 {关节名: 角度}
    """
    real = {}

    # 顺序严格对应：0-waist,1-shoulder,2-elbow,3-wrist_roll,4-wrist_flip,5-gripper
    if len(blender_angles) >= 1:
        real["waist"] = blender_angles[0]

    if len(blender_angles) >= 2:
        a = blender_angles[1]
        real["shoulder"] = 90+20 - a  # 肩

    if len(blender_angles) >= 3:
        a = blender_angles[2]
        real["elbow"] = -a+10  # 肘

    if len(blender_angles) >= 4:
        real["wrist_roll"] = blender_angles[3]  # 腕滚

    if len(blender_angles) >= 5:
        a = blender_angles[4]
        real["wrist_flip"] = -a  # 腕翻

    if len(blender_angles) >= 6:
        a = blender_angles[5]
        real["gripper"] =   a  # 夹爪

    return real


def main():
    global serial_port,UDP_IP,UDP_PORT
    
    print("=" * 60)
    print(" 机械臂UDP实时控制程序 ")
    print(" 逻辑：接收Blender数据 → 角度映射 → 批量驱动关节 ")
    print("=" * 60)

    # 1. 初始化机械臂
    try:
        cfg = ArmConfig()
        cfg.port = serial_port
        cfg.baudrate = 1000000

        arm = ArmDriver(cfg)
        print("[系统] 正在连接机械臂...")
        
        if not arm.initialize(auto_home=False):
            print("[错误] 机械臂初始化失败！")
            return

        print("[成功] 机械臂已连接就绪")
        time.sleep(0.2)
        
        #进行复位
        print("开始复位")
        arm.move_to_home()
        time.sleep(3)
        print("复位完成")

    except Exception as e:
        print(f"[异常] 机械臂初始化失败：{e}")
        return

    # 2. 启动UDP监听
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind((UDP_IP, UDP_PORT))
    print(f"[UDP] 监听端口 {UDP_PORT} 等待Blender数据...\n")

    count = 0
    try:
        while True:
            data, addr = sock.recvfrom(2048)
            count += 1

            try:
                # 解析数据（支持字符串列表 或 JSON格式）
                data_str = data.decode().strip()
                blender_angles = json.loads(data_str)  # Blender发的是列表

                # 映射角度
                real_joints = map_blender_list_to_real(blender_angles)

                # 🔥 批量控制所有关节（核心接口）
                arm.set_joint_angles(real_joints, speed=1000, wait=False)

                # 打印状态
                print(f"[{count}] 接收: {blender_angles}")
                print(f"      输出: {real_joints}")

            except Exception as e:
                print(f"[{count}] 数据解析错误: {e} → 原始数据: {data_str}")

    except KeyboardInterrupt:
        print("\n[退出] 程序停止")
    finally:
        arm.close()
        sock.close()

if __name__ == "__main__":
    main()