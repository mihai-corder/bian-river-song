# 汴河春晓 · Bian River Song

**如果《清明上河图》里的人都暂时离开，汴河边还会剩下什么？**

![虹桥上的摊棚、编木拱与汴河上的船只](media/hongqiao.jpg)

桥上还摆着茶碗，酒铺的门没有关，系在岸边的货船随水面轻晃。从城外村道到城内屋脊，六个镜头穿过同一座可以自由换机位的 Blender 场景。

*An explorable, procedurally built Blender interpretation of Zhang Zeduan’s Qingming scroll. Six shots, one continuous 3D world. Built with Blender Python and rendered in Cycles.*

**[下载可编辑工程与 60 秒原片](https://github.com/mihai-corder/bian-river-song/releases)** · [历史依据](docs/reference_map.md) · [镜头表](docs/shotlist.md) · [迭代记录](docs/iterations.md)

| 项目 | 公开版本 |
|---|---|
| 画面 | 2048 × 1080 · 24 fps · 1,440 帧 · H.264 |
| 音轨 | 48 kHz 立体声，程序合成风声、水流和木构声 |
| 场景 | 294 个对象，274 个网格数据块，1,473,124 个多边形，70 种材质 |
| 镜头 | 6 台时间线相机，另有 4 台检查相机 |
| 动画 | 13 艘船、柳枝、棚布、烟气、水面与灯火；不含人物 |

| 舟边 · 14 秒 | 铺前 · 41 秒 |
|---|---|
| ![沿岸货船和系泊缆索](media/quay.jpg) | ![酒铺门口的布匹、陶器与灯具](media/market.jpg) |

## 打开工程

从 Releases 下载 `BianRiverSong.blend`，用 Blender 4.5 LTS 打开。工程不依赖外链模型、图片或字体。小键盘 0 进入或退出摄像机视图；拖动时间线到第 600 帧看桥洞，第 840 帧看桥市，第 1068 帧看酒铺。想看反面，可在大纲视图选中 `QA 01 | reverse span`，用 Ctrl + 小键盘 0 设为活动相机；换帧可能切回原剪辑。

只想看影片，下载 `BianRiverSong_2K_60s.mp4` 即可。公开文件的校验值见 [SHA256SUMS.txt](SHA256SUMS.txt)。

## 从源码建场

下面的命令在仓库根目录执行。让 `blender` 指向 Blender 4.5 可执行文件；若不在 PATH 中，用实际可执行文件路径替换。可选：把 `BIAN_CJK_FONT` 设为有权使用且支持繁体中文的字体文件路径，用于生成立体招牌。若找不到可用字体，建场仍会完成，但不生成招牌字形。

```sh
blender -b --factory-startup --python-exit-code 1 -P src/build.py -- --revision v05 --samples 72
blender -b BianRiverSong_v05.blend --python-exit-code 1 -P src/validate_scene.py
blender -b BianRiverSong_v05.blend -o "//review/bridge_####" -f 600
```

首条命令重新生成独立的 `BianRiverSong_v05.blend`，不需要下载母版。第二条校验剪辑点、分辨率、几何与依赖；第三条输出一张静帧。Blender 版本、字体和设备不同，成像可能略有差异。

### 可选：重渲 60 秒影片

使用独立的 Python 3.10+ 安装音频与编码依赖，Blender 仍使用自带的 Python。预留至少 9 GiB 空间，建议保留更多。默认使用 NVIDIA OptiX/CUDA；没有兼容显卡会切到 CPU，可能耗时较长。

```sh
python -m pip install -r requirements.txt
python src/queue.py --revision v05 --samples 72 --engine cycles --adaptive 0.040
```

队列复用相同设置下通过检查的 PNG 帧。若要暂停，在项目根目录创建空文件 `PAUSE_RENDER`；移除该文件后重复同一命令即可续渲。改变场景后请换用新修订名。最终输出位于 `renders/BianRiverSong_2K_60s.mp4`。

## 模块和依据

- [地貌与水系](src/landscape.py)、[建筑与沿街生活](src/architecture.py)、[桥船](src/river_assets.py) 按米制世界坐标生成，不靠单幅背景拼接。
- [光照与机位](src/cinematography.py)、[渲染循环](src/render.py)、[合成环境声](src/ambience.py) 分开实现，可以单独调整。
- [建筑考据](docs/architecture_sources.md)与[桥船考据](docs/river_sources.md)区分画面可见内容和工程推断。底本是[北京故宫博物院藏张择端《清明上河图》卷](https://www.dpm.org.cn/collection/paint/228226.html)。这不是汴京全城测绘，背街布局、尺寸、材质色彩和无人状态均有创作成分。

## 授权

原创程序代码使用 [MIT 许可证](LICENSE)。原创文档、工程、剧照、音视频和第三方参考资料的范围见 [NOTICE.md](NOTICE.md)。仓库不包含博物馆原画扫描、外部字体文件、Blender 或 FFmpeg 可执行文件。
