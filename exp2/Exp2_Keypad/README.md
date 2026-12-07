# 实验二：4×4 矩阵键盘驱动

> 平台：STM32F103C8T6 最小系统板 + 1.8 寸 ST7735S SPI TFT（128×160，竖屏）  
> 开发环境：Keil MDK 5.42 / Arm Compiler 6.23（armclang），STM32F10x 标准外设库 V3.5.0  
> 工程结构：按 Keil 新建工程教程的标准四文件夹（CMSIS / FWLIB / STARTUP / USER），工程文件放在 `USER` 下

## 一、实验任务与效果

1. TFT 屏顶部**固定显示姓名和学号**；
2. 扫描 4×4 矩阵键盘，把**当前按下那个键**的值显示在 TFT 上，其余按键不显示；16 个按键依次对应 `0~F` 共 16 个十六进制字符，按实物键帽的排列顺序编号（见 4.2 节）。

界面分两部分：

- **顶部蓝色标题栏**：第一行“姓名:周则均”，第二行“学号:202409502216”，上电后固定不变；
- **键值区**：屏幕其余部分保持黑底，只显示最近一次按下的那个键对应的字符，放大 4 倍、居中；
  数字 `0~9` 为白色，字母 `A~F` 为黄色。上电未按键时该区域为空。

键帽排列（物理位置，从左到右、从上到下）：

```text
 7   3   B   F
 6   2   A   E
 5   1   9   D
 4   0   8   C
```

下图为按下 `A` 键时的屏幕效果（用工程内实际字模逐像素模拟，布局与程序一致）：

![按下 A 键时的显示效果](preview.png)

## 二、硬件连接

### 2.1 TFT（与实验一相同）

| TFT 模块引脚 | STM32F103C8T6 | 说明 |
| --- | --- | --- |
| VCC | 3.3V | 电源正 |
| GND | GND | 电源地 |
| SCL / CLK | PB9 | 软件 SPI 时钟 |
| SDA / MOSI | PB8 | 软件 SPI 数据 |
| RES / RST | PB6 | 复位，低有效 |
| DC / RS | PB7 | 0=命令，1=数据 |
| CS | PB5 | 片选，低有效 |
| BLK / LED | 3.3V | 背光 |

### 2.2 4×4 矩阵键盘

| 键盘线 | STM32F103C8T6 | 方向 | 配置 |
| --- | --- | --- | --- |
| KEY8 | PA7 | 行 0 | 推挽输出 |
| KEY7 | PA6 | 行 1 | 推挽输出 |
| KEY6 | PA5 | 行 2 | 推挽输出 |
| KEY5 | PA4 | 行 3 | 推挽输出 |
| KEY4 | PB11 | 列 0 | 上拉输入 |
| KEY3 | PB10 | 列 1 | 上拉输入 |
| KEY2 | PB1 | 列 2 | 上拉输入 |
| KEY1 | PB0 | 列 3 | 上拉输入 |

> TFT 占用 PB5~PB9，键盘占用 PB0、PB1、PB10、PB11，**没有引脚冲突**；PA4~PA7 也不是 JTAG 引脚，可直接使用。

## 三、工程结构

```text
Exp2_Keypad/
├─ CMSIS/                       CMSIS 内核与系统文件
│  ├─ core_cm3.c/.h
│  ├─ stm32f10x.h
│  └─ system_stm32f10x.c/.h
├─ FWLIB/                       STM32F10x 标准外设库 V3.5.0
│  ├─ inc/                      全部外设头文件
│  └─ src/                      全部外设源文件
├─ STARTUP/
│  └─ startup_stm32f10x_md.s    STM32F103C8 属于中密度（MD）
├─ HARDWARE/                    板级驱动
│  ├─ TFT/ tft.c、tft.h、font.h ST7735S 软件 SPI 驱动与字库
│  ├─ DELAY/ delay.c、delay.h   SysTick 微秒/毫秒延时
│  └─ KEY/ key.c、key.h         4×4 矩阵键盘驱动
├─ USER/
│  ├─ Src/main.c                实验主程序（GB2312 编码）
│  ├─ Src/stm32f10x_it.c        中断服务函数
│  ├─ Include/                  stm32f10x_conf.h、stm32f10x_it.h
│  ├─ Objects/                  Keil 编译输出（自动生成）
│  ├─ Listings/                 Keil 列表文件（自动生成）
│  └─ Exp2_Keypad.uvprojx       Keil 工程文件
├─ Exp2_Keypad.hex              已编译好的固件，可直接烧录
├─ preview.png                  显示效果图
└─ README.md
```

与实验一相比，工程文件从 `PROJECT/` 移到了 `USER/`，`CORE/` 改名为 `CMSIS/`，`system_stm32f10x.c` 也放进 `CMSIS/`，与 Keil 新建工程教程的四个标准文件夹一致；板级驱动统一放在额外的 `HARDWARE/` 中。

Keil 中的分组与文件夹对应：

| Keil 分组 | 文件 |
| --- | --- |
| CMSIS | `core_cm3.c`、`system_stm32f10x.c` |
| FWLIB | `misc.c` 及全部 `stm32f10x_*.c` |
| STARTUP | `startup_stm32f10x_md.s` |
| HARDWARE | `tft.c`、`delay.c`、`key.c` |
| USER | `main.c`、`stm32f10x_it.c` |

包含路径（相对 `USER/`）：

```text
..\CMSIS;..\USER\Include;..\FWLIB\inc;..\STARTUP;..\HARDWARE\TFT;..\HARDWARE\DELAY;..\HARDWARE\KEY
```

## 四、矩阵键盘原理

### 4.1 扫描方法

4 根行线作为**推挽输出**，4 根列线作为**上拉输入**：

1. 平时 4 根行线全部输出高电平，列线被内部上拉电阻拉高，键盘不耗电；
2. 依次把某一行拉低，其余行保持高电平；
3. 读 4 根列线：若某列为低，说明“该行 × 该列”的按键被按下；
4. 行号 `i`（0~3）和列号 `j`（0~3）组合得到该按键的**物理位置**：

```c
pos = i * 4 + j;    /* 0 ~ 15，行优先 */
```

> 位置 `pos` 只表示“第几行第几列”，屏幕上显示哪个字符由 `key.c` 的 `key_char[]` 查表得到（见 4.2 节）。

### 4.2 键位映射

按最小系统板的接线，16 个按键的物理位置与显示字符的对应关系如下：

| 行（i） | 行引脚 | 列 KEY4<br>PB11（j=0） | 列 KEY3<br>PB10（j=1） | 列 KEY2<br>PB1（j=2） | 列 KEY1<br>PB0（j=3） |
| --- | --- | --- | --- | --- | --- |
| KEY8（i=0） | PA7 | S1 → `7` | S2 → `3` | S3 → `B` | S4 → `F` |
| KEY7（i=1） | PA6 | S5 → `6` | S6 → `2` | S7 → `A` | S8 → `E` |
| KEY6（i=2） | PA5 | S9 → `5` | S10 → `1` | S11 → `9` | S12 → `D` |
| KEY5（i=3） | PA4 | S13 → `4` | S14 → `0` | S15 → `8` | S16 → `C` |

这 16 个键按物理位置从 1 数到 16，对应十六进制数 `0~F`：第 1 个是 `7`、第 3 个是 `B`（十进制 11）、第 4 个是 `F`（十进制 15）。`key.c` 里用一张字符表描述这个关系，下标是物理位置 `pos`：

```c
static const char key_char[KEY_NUM] =
{
    '7', '3', 'B', 'F',
    '6', '2', 'A', 'E',
    '5', '1', '9', 'D',
    '4', '0', '8', 'C'
};
```

如果实物键盘的丝印顺序不同，只需要改 `key_char[]` 这 16 个字符（或在行列接反时调 `key_row_pin[]`、`key_col_pin[]` 的顺序）。

### 4.3 消抖与松手检测

`KEY_Scan()` 的流程：

```text
逐行拉低 → 读列线
   └─ 有低电平 → 延时 10 ms 再确认一次
        └─ 仍为低 → 计算位置 pos = i*4+j
             └─ 等待所有按键松开（KEY_IsPressed()==0）
                  └─ 返回键值（一次按下只上报一次）
```

- **按下消抖**：第一次发现低电平后等 10 ms 再读，过滤机械抖动；
- **松手等待**：`while(KEY_IsPressed()) delay_ms(10);`，避免按住不放时键值反复刷新；
- **无按键**：返回 `KEY_NONE`（0xFF）。

## 五、显示界面

屏幕为竖屏 128×160，坐标以左上角为原点：

| 区域 | 坐标/尺寸 | 内容 |
| --- | --- | --- |
| 标题栏 | `(0,0)`~`(127,27)`，高 28 | 姓名、学号，蓝底 |
| 分隔线 | `y=28` | 灰色 1 px |
| 键值区 | `y=29`~`159`，未按键时为纯黑 | 只显示当前按下的那一个字符 |

键值区只画一个 8×16 ASCII 字符，用 `LCD_ShowCharZoom()` 放大 4 倍（每个字模像素画成 4×4 的方块）：

- 尺寸 `8×4=32` 宽、`16×4=64` 高；
- 水平居中：`KEY_X = (128-32)/2 = 48`；
- 竖直居中：`KEY_Y = 62`，在标题栏下方的 131 px 里居中（`62 + 64/2 = 94 ≈ (29+159)/2`）。

每次按键的处理顺序：

1. 先用黑色填掉 `KEY_X, KEY_Y` 起的 32×64 区域，擦掉上一个字符；
2. 再用 `LCD_ShowCharZoom()` 画新字符，0~9 白色、A~F 黄色，背景恒为黑色。

因为每次都先擦掉固定的一块区域，屏幕上永远只有一个字符，不会留下上一个键的痕迹。

## 六、关键函数

| 函数 | 作用 |
| --- | --- |
| `KEY_Init()` | 使能 GPIOA/GPIOB 时钟；PA4~PA7 推挽输出高；PB0/PB1/PB10/PB11 上拉输入 |
| `KEY_Scan()` | 逐行扫描、10 ms 消抖、等待松手，返回物理位置 0~15 或 `KEY_NONE` |
| `KEY_IsPressed()` | 4 行全部拉低，判断是否有任意按键按下 |
| `KEY_GetChar()` | 物理位置 0~15 查 `key_char[]`，得到显示字符 `'0'~'9'`、`'A'~'F'` |
| `UI_ShowHeader()` | 绘制固定姓名、学号标题栏 |
| `UI_ShowKey()` | 擦掉上一个字符，显示这一次按下的字符（放大 4 倍、居中、按字符选颜色） |
| `LCD_ShowCharZoom()` | 8×16 ASCII 字模按整数倍放大显示 |
| `LCD_ShowChinese()` | 显示 12×12 汉字 + 6×12 ASCII 混排字符串 |

## 七、编译与下载

### 7.1 编译

1. 用 Keil MDK5 打开 `USER/Exp2_Keypad.uvprojx`；
2. 工程已配置为 `STM32F103C8`、`STM32F10X_MD`、`USE_STDPERIPH_DRIVER`，编译器为 **Arm Compiler 6（V6.23 / armclang）**；
   `Options for Target → Target → ARM Compiler` 里应显示 `V6.23`，工程文件的 `<uAC6>1</uAC6>` 与之一致；
3. 按 `F7` 编译。

> **为什么要用 AC6**：MDK 5.37 以后官方不再随安装包提供 Arm Compiler 5（AC5），只有 AC6。
> 本工程原来的 `core_cm3.c`（CMSIS 4 老版本）用的是 AC5 专有内嵌汇编，`__GNUC__` 分支又是
> naked 函数里写 C 语句，armclang 会报 `non-ASM statement in naked function`。
> 现在 `core_cm3.c` 顶部加了 `#if defined(__ARMCC_VERSION) && (__ARMCC_VERSION >= 6010050)` 判断：
> 用 AC6 时跳过整个实现体（`core_cm3.h` 里已有 static inline 版本，标准外设库与本工程都没有调用
> 剩下的那些符号），用 AC5 时行为完全不变。

本机实际编译结果（MDK 5.42 + Arm Compiler 6.23）：

```text
Build target 'Exp2_Keypad'
Program Size: Code=9152 RO-data=4016 RW-data=4 ZI-data=1652
".\Objects\Exp2_Keypad.axf" - 0 Error(s), 0 Warning(s).
```

> 注意两点：
> 1. 工程文件里 `<uAC6>` 必须是 **1**。如果只在 Keil 的下拉框里选了 `V6.23` 而 `<uAC6>` 仍为 0，
>    Keil 会去调用 AC6 目录里的 AC5 兼容驱动 `ArmCC`，报
>    `CreateProcess failed ... ARMCLANG\Bin\ArmCC`（该文件默认不存在）；
> 2. `Options for Target → C/C++ → Misc Controls` 里加了 `-Wno-invalid-source-encoding`，
>    因为 `main.c` 是 GB2312 编码，AC6 会对汉字字符串报编码警告（AC5 不报）。这个开关只对 AC6 有效，
>    若改回 AC5 编译需要把它删掉。

### 7.2 下载

- 烧录器为 **DAPlink**：SWD 接口接 `SWDIO=PA13`、`SWCLK=PA14`、`GND`、`3.3V`；
- Keil 中 `Options for Target → Debug` 选择 **CMSIS-DAP Debugger**，即可下载/调试；
- 也可以直接烧录根目录下已编译好的 `Exp2_Keypad.hex`。

### 7.3 编码说明（重要）

`USER/Src/main.c` 使用 **GB2312/GBK** 保存，因为 Keil 默认按 ANSI（中文 Windows 即 GB2312）读取源文件，这样“姓名”“学号”等汉字字面量编译后正好是 2 字节 GB2312 内码，能与 `font.h` 的索引匹配。

- 用 Keil 打开：默认即可正常显示中文；
- 用 VS Code 打开：选择 `Reopen with Encoding → GB18030`，**不要**保存为 UTF-8，否则汉字变成 3 字节 UTF-8，查表失败、屏幕不显示中文；
- 其余 `.c/.h` 文件均为 ASCII，不受影响。

## 八、常见问题

| 现象 | 排查方向 |
| --- | --- |
| 按某个键，显示的是同列/同行另一个键值 | 行或列的顺序接反了，调整 `key.c` 中 `key_row_pin[]` / `key_col_pin[]` 的顺序 |
| 所有键都没反应 | 检查 PA4~PA7、PB0/PB1/PB10/PB11 是否接对；列线必须配置为上拉输入；用万用表确认按下时列线能被拉低 |
| 按键时好时坏、偶尔连发 | 增大 `KEY_Scan()` 中的 `delay_ms(10)`；检查杜邦线接触和键盘排线 |
| 按住不放只显示一次 | 正常，程序采用“松手后再返回”的策略；若需要连发可去掉等待松手的循环 |
| 屏幕无显示/白屏 | 先按实验一排查 TFT 的 CS、DC、SDA、SCL、RST、背光；本实验 TFT 驱动与实验一相同 |
| 汉字不显示 | `main.c` 被另存为 UTF-8；重新用 GB2312 保存，或确认 `font.h` 中有对应汉字 |
| 颜色红蓝互换 | 修改 `tft.c` 的 `LCD_direction()` 中 `0x36` 寄存器的 BGR 位 |

## 九、实验结论

本实验按 Keil 新建工程教程的标准结构组织了工程：`CMSIS` 放内核与系统文件，`FWLIB` 放标准外设库，`STARTUP` 放启动文件，`USER` 放主程序、中断文件和 Keil 工程，板级驱动集中在 `HARDWARE`。

软件上采用“逐行拉低、读列线”的方式扫描 4×4 键盘，通过 10 ms 延时消抖和松手检测保证一次按下只得到一个键值；扫描得到的是物理位置 `pos = i*4+j`（0~15），再用 `key_char[]` 查表换算成该按键对应的字符，本实验的 16 个键依次为 `7 3 B F / 6 2 A E / 5 1 9 D / 4 0 8 C`，覆盖 `0~F` 全部十六进制字符。显示部分复用了实验一的 ST7735S 驱动：顶部固定显示姓名、学号，下方**只显示当前按下的那一个字符**——把 8×16 字模放大 4 倍（每个像素画成 4×4 方块）居中绘制，0~9 用白色、A~F 用黄色，每次按键前先擦掉那块固定区域，因此屏幕上不会同时出现两个字符，也不会留下上一个键的残影。工程在 Keil MDK 5.42 + Arm Compiler 6.23 下编译通过（0 error / 0 warning），固件 Code 约 9 KB、RO-data 约 4 KB（AC6 生成的代码比 AC5 略大），可正常烧录到 STM32F103C8T6。
