# 装配模型、剖面与落点检查

## 环境与边界

在项目的临时环境中使用 Python 3.10+。把本副本的 `scripts` 目录加入项目生成器的 `sys.path`。不要把项目脚本、缓存、依赖或渲染结果写进技能目录。以下示例用 `manifold3d` 4.x，允许使用具备等价实体求交、截面和可见性检查能力的现有 CAD 环境。

```powershell
# 在项目根目录执行。$skill 为本副本的绝对路径。
python -m venv work\.venv
$py = ".\work\.venv\Scripts\python.exe"
& $py -m pip install "manifold3d>=4,<5" numpy
& $py "$skill\scripts\test_checks.py"
```

保留模型精度、细分数和单位。数值误差阈值受模型大小和曲面离散方式影响。两同心圆用同向正 96 边形离散时，名义径向间隙 0.2 mm 在边中点约为 0.199893 mm。临界配合要用解析尺寸或提高细分数交叉核对。需要调整时先查明原因，在检查记录中说明依据。不能用增大阈值、删除碰撞件、关闭失败项或切换布局来掩盖错误。依赖无法使用时明确哪些核验未完成。

## 一套参数，多个观察方向

下面是一段可运行的最小例子。轴与带孔套筒共轴，轴径 16 mm，套筒外径 24 mm。切面在世界坐标 x=0，观察者位于 +x 端，画面右侧对应 +z。示例没有配合公差。

```python
from manifold3d import Manifold as M
from svg_iso_kit import IsoCamera, pts_str
from assembly_qa import check_assembly, section, view_matrix

def cylinder(length, radius):
    return M.cylinder(length, radius, quality=96, center=True).rotate((0, 90, 0))

parts = {"shaft": cylinder(120, 8),
         "sleeve": cylinder(55, 12) - cylinder(57, 8)}
print(check_assembly(parts, contacts=[("shaft", "sleeve")]))
front = IsoCamera(90, 0, cx=900, cy=250, scale=7)
cuts = section(parts, front, 0, require=("shaft", "sleeve"))
for key, shape in cuts.items():
    contours = ["M" + pts_str((front.cx + front.scale*u, front.cy + front.scale*v)
                              for u, v in loop) + "Z" for loop in shape.to_polygons()]
    print(key, " ".join(contours))  # 单个 path，fill-rule="evenodd" 保留内孔
main = IsoCamera(37, 24)
outlines = {k: m.transform(view_matrix(main)).project() for k, m in parts.items()}
```

`view_matrix` 输出三个有向坐标，依次为向右、向下、朝观察者，仍以毫米计。`section` 的深度为切面上任一点与相机 `E` 的点积。避开恰好落在零件端面的退化切片。`require` 只证明有截面，还需检查孔数、闭环、角位置、轮廓和接触面。`project()` 得到投影轮廓，不能单独确定前后遮挡。对剖视、分解视图和正常装配分别保留可见实体集合。

## 逐项核验

| 问题 | 操作与判据 |
|---|---|
| 零件穿透 | `check_assembly(parts)` 先排除包围盒分离的组合，再求实体交集体积。空实体、重叠超阈值或非有限值会报错。每个需要独立核验的零件使用单独 ID。 |
| 支架悬空、缺少间隙 | 显式列出 `contacts=[("bracket","post")]` 和 `clearances=[("disc","bridge",2.0)]` 等接口。示例 2 mm 仅演示参数。没有穿透不代表已经连接。最小距离为零也可能仅为点接触，另核对承载面、轴向搭接和传力路径。 |
| 同轴与径向配合 | 由同一中心线生成轴、孔、轴承及轮毂。调用 `check_axis_fit(journal, seat, min_overlap_mm=required)`。每段用两个世界坐标三维端点表示，只传轴颈和座孔的有效段。检查方向、径向偏差和实际搭接长度。孔径与轴径另查。按状态分别检查压紧、释放和自由转动。密封压缩、过盈或焊接应以装配态几何或独立的设计计算说明。 |
| 拆装碰撞 | 按步骤移除已拆部件，让活动件处于释放位置，再调用 `check_translation(moving, fixed, (0, height, 0))`。它计算每个活动实体起止姿态的凸包，适用于直线平移。凹件可能误报，可拆成凸件复核。旋转、弯曲路径或不同步运动须另建连续包络或报告采样范围和局限。 |
| 引线指错件 | `main.leader3d(..., part_id="shaft")` 或 `callout2d(..., part_id="shaft")` 输出 `circle data-part`。对保存后的 SVG 调用 `check_targets(svg, "layer-main-annotations", visible, main, expected=["shaft"])`。传入完整遮挡集合和按绘制顺序列出的目标 ID，遮挡件不能漏掉。若落在孔或遮挡件上，换锚点或观察方向。 |
| 视图坐标 | 每个视图单独校核。目标圆心必须是根画布的绝对坐标，避免祖先变换、CSS 位移、嵌套视口或复用实例。剖面用切片内外环做点包含测试。开口或空腔的说明不做实体命中断言，另查边界与图面。 |

## 放卷设备的复查示例

- 明确观察端、轴向和走料方向。两圆心在同一垂直于轴线的平面上。`external_tangent(c1, r1, c2, r2, side)` 返回外切点与共同法向，`side` 取 ±1。按真实进出料选择切线，先排除卷筒与导辊互穿，再验证半径向量与切线垂直。考虑厚度时统一中性面半径。进出口之间沿辊面画接触弧，禁止用穿辊的弦代替。交叉走带另求内公切线。
- 胀键在卷芯内传递转矩。让 A-A 穿过实际胀键组。保留全卷与卷芯比例，以独立放大区呈现气囊、槽口和接触关系。只在有资料支持时指定复位方式、工作气压或确切键数。
- 校核轴头与支座接口，圆轴颈不能直接向方口传递转矩。制动盘随轴转动，制动钳经托架连接机架。核对钳桥、摩擦片、轮毂、螺栓孔及充气嘴的相对位置。制动力矩与放卷旋向相反，胀紧压力和放卷张力是不同的物理量。
- 如演示换卷，分别检查松闸、解除上盖或夹头约束、移出整卷和抽轴。验证非制动端最大外径能否通过卷芯。上述结构是检查思路，实际轴端、夹头与制动方式按设备资料选择。

## 返修与交付

- 对旧图先列出能复现的错误，区分方向错误、比例误差、示意简化及未知参数。一次修改一组关联的几何约束，保持其余已确认的结构不变。
- 在工作目录保存建模脚本、输入参数、工况、检查记录和旧版。模型、剖面、SVG 与 PNG 应来自同一轮生成。标注、遮挡或材料改动后重查最终图。报告实际测试过的组合，不能把包围盒筛选数量说成实体求交次数。
- 如果交付 GLB，复用相同的零件 ID 和网格，按功能分组。毫米换算成米。改变坐标手性时同步处理绕序和法线。验证文件能解析、零件没有丢失、尺寸方向一致。模型和插图都要标明示意假设。
