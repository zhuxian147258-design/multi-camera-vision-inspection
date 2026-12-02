import sys
import threading
import msvcrt
from ctypes import *
import numpy as np
import time
import cv2

# ---------- 海康 MVS SDK 路径设置（自动定位 MvImport 目录） ----------
def _setup_mvs_sdk():
    """把 MvImport 目录加入 sys.path，并预加载与本机 Python 位数一致的相机运行库。"""
    import os
    import sys
    import ctypes

    here = os.path.dirname(os.path.abspath(__file__))
    candidates = [
        os.path.join(here, "MvImport"),                                          # 脚本目录下
        os.path.join(os.path.dirname(here), "MvImport"),                         # 项目根目录下
        r"C:\Program Files (x86)\MVS\Development\Samples\Python\MvImport",       # MVS 默认安装位置
        r"D:\MVS\MVS\Development\Samples\Python\MvImport",                       # 旧机器的安装位置
    ]
    for d in candidates:
        d = os.path.normpath(d)
        if os.path.isfile(os.path.join(d, "MvCameraControl_class.py")):
            if d not in sys.path:
                sys.path.insert(0, d)
            break
    else:
        raise ModuleNotFoundError(
            "未找到海康 MVS 的 MvImport 目录（其中应包含 MvCameraControl_class.py）。\n"
            "请先安装 MVS 客户端，或把 MVS 安装目录下 Development\\Samples\\Python\\MvImport "
            "整个文件夹复制到脚本所在目录。\n已尝试：\n  " + "\n  ".join(candidates)
        )

    # 64 位 Python 必须加载 Win64_x64 下的 DLL，否则会报 OSError 193（不是有效的 Win32 程序）
    runtime = os.path.join(
        r"C:\Program Files (x86)\Common Files\MVS", "Runtime",
        "Win64_x64" if sys.maxsize > 2 ** 32 else "Win32_i86",
    )
    dll_path = os.path.join(runtime, "MvCameraControl.dll")
    if os.path.isfile(dll_path):
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(runtime)
        ctypes.WinDLL(dll_path)   # 预加载，保证后续按名字加载时命中正确架构的 DLL


_setup_mvs_sdk()
from MvCameraControl_class import *

g_bExit = False

# 显示图像
def image_show(image):
    image = cv2.resize(image, (600, 400), interpolation=cv2.INTER_AREA)
    cv2.imshow('test', image)
    k = cv2.waitKey(1) & 0xff





 #实现GetImagebuffer函数取流，HIK格式转换函数
def work_thread_1(cam=0, pData=0, nDataSize=0):
    stFrameInfo = MV_FRAME_OUT_INFO_EX()
    memset(byref(stFrameInfo), 0, sizeof(stFrameInfo))
    print("work_thread_1!\n")
    img_buff = None
    while True:
        ret = cam.MV_CC_GetOneFrameTimeout(pData, nDataSize, stFrameInfo, 1000)
        if ret == 0:
            print ("MV_CC_GetOneFrameTimeout: Width[%d], Height[%d], nFrameNum[%d]"  % (stFrameInfo.nWidth, stFrameInfo.nHeight, stFrameInfo.nFrameNum))
            time_start = time.time()
            stConvertParam = MV_CC_PIXEL_CONVERT_PARAM()
            memset(byref(stConvertParam), 0, sizeof(stConvertParam))
            if IsImageColor(stFrameInfo.enPixelType) == 'mono':
                print("mono!")
                stConvertParam.enDstPixelType = PixelType_Gvsp_Mono8
                nConvertSize = stFrameInfo.nWidth * stFrameInfo.nHeight
            elif IsImageColor(stFrameInfo.enPixelType) == 'color':
                print("color!")
                stConvertParam.enDstPixelType = PixelType_Gvsp_BGR8_Packed  # opecv要用BGR，不能使用RGB
                nConvertSize = stFrameInfo.nWidth * stFrameInfo.nHeight* 3
            else:
                print("not support!!!")
            if img_buff is None:
                img_buff = (c_ubyte * stFrameInfo.nFrameLen)()
            # ---
            stConvertParam.nWidth = stFrameInfo.nWidth
            stConvertParam.nHeight = stFrameInfo.nHeight
            stConvertParam.pSrcData = cast(pData, POINTER(c_ubyte))
            stConvertParam.nSrcDataLen = stFrameInfo.nFrameLen
            stConvertParam.enSrcPixelType = stFrameInfo.enPixelType
            stConvertParam.pDstBuffer = (c_ubyte * nConvertSize)()
            stConvertParam.nDstBufferSize = nConvertSize
            ret = cam.MV_CC_ConvertPixelType(stConvertParam)
            if ret != 0:
                print("convert pixel fail! ret[0x%x]" % ret)
                del stConvertParam.pSrcData
                sys.exit()
            else:
                print("convert ok!!")
                # 转OpenCV
                # 黑白处理
                if IsImageColor(stFrameInfo.enPixelType) == 'mono':
                    img_buff = (c_ubyte * stConvertParam.nDstLen)()
                    cdll.msvcrt.memcpy(byref(img_buff), stConvertParam.pDstBuffer, stConvertParam.nDstLen)
                    img_buff = np.frombuffer(img_buff,count=int(stConvertParam.nDstLen), dtype=np.uint8)
                    img_buff = img_buff.reshape((stFrameInfo.nHeight, stFrameInfo.nWidth))
                    print("mono ok!!")
                    image_show(image=img_buff)  # 显示图像函数
                # 彩色处理
                if IsImageColor(stFrameInfo.enPixelType) == 'color':
                    img_buff = (c_ubyte * stConvertParam.nDstLen)()
                    cdll.msvcrt.memcpy(byref(img_buff), stConvertParam.pDstBuffer, stConvertParam.nDstLen)
                    img_buff = np.frombuffer(img_buff, count=int(stConvertParam.nDstBufferSize), dtype=np.uint8)
                    img_buff = img_buff.reshape(stFrameInfo.nHeight,stFrameInfo.nWidth,3)
                    print("color ok!!")
                    image_show(image=img_buff)  # 显示图像函数
                time_end = time.time()
                print('time cos:', time_end - time_start, 's')
        else:
            print ("no data[0x%x]" % ret)
        if g_bExit == True:
                break
