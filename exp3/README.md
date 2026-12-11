# 实验三：SPI 主从通信（STM32 主机 + EPM240 从机 + ModelSim 仿真）

> 主机：**Keil + STM32F103C8T6**，4 个普通 GPIO 模拟 SPI（软件 SPI）
> 从机：**Quartus + EPM240T100C5**，Verilog 写一个 50 MHz 同步的 SPI 从机
> 仿真：**ModelSim**，主机模型 + 从机 + 顶层，内容自加 1 跑 12 条命令（每条写帧 + 读帧）
> 教程：[教程-零基础完成SPI通信.md](教程-零基础完成SPI通信.md)（原理与代码）
> 图文操作：[教程-图形界面仿真与断点.md](教程-图形界面仿真与断点.md)（ModelSim / Keil 纯鼠标步骤 + 截图）

## 一、任务

按课件《软件SPI通信》做三件事：

1. **主机**（课件第 5 页作业）：新建 STM32F103 空工程，新增 `SPI.c`、`SPI.h`、`main.c`，用 SPI 接口循环输出自己定义的字符，每个字符 16 bit；
2. **从机**（课件第 6～8 页）：用 Verilog 写从机，`sck`、`cs` 打一拍做边沿检测，每个 SCK 边沿收发各移一位，`CS` 上升沿锁存命令并用 `case` 决定返回什么；
3. **仿真**（课件第 9～11 页作业）：写主机模块、从机模块、顶层，内容自加 1 连续跑，用波形说明系统正常工作、从机能正确响应命令。

## 二、连线

| 信号 | STM32 | 方向 | CPLD | 说明 |
| --- | --- | --- | --- | --- |
| SPI_CS | PC13 | STM32 → CPLD | PIN_61（IO61） | 片选，低有效 |
| SPI_SCK | PC14 | STM32 → CPLD | PIN_57（IO57） | 时钟，空闲为高 |
| SPI_MOSI | PC15 | STM32 → CPLD | PIN_55（IO55） | 主机输出 |
| SPI_MISO | PA0 | CPLD → STM32 | PIN_53（IO53） | 从机输出 |
| GND | GND | — | GND | **必须共地** |

`clk` 是 CPLD 板载 50 MHz 晶振（QSF 里暂写 `PIN_12`，按自己板子核对）。

## 三、通信参数

| 参数 | 取值 |
| --- | --- |
| 数据宽度 | 16 bit 一帧 |
| 位序 | MSB first |
| CS / SCK 空闲 | 都是高（CPOL = 1） |
| 采样 / 更新 | 下降沿采样 MOSI，上升沿移位 MISO |
| SCK 频率 | 约 200 kHz（半周期 2 µs） |
| 一帧 CS 低 | 68 µs（2 + 16×4 + 2） |
| 帧间 CS 高 | 20 µs |
| 一条命令 | 写一帧 + 紧跟一帧读，共两帧 |

响应规则（从机）：**回 `cmd + 1`**。

| 收到 | 紧接着的读帧返回 |
| --- | --- |
| `0x0000` | `0x0001` |
| `0x0004` | `0x0005` |
| `0x0008` | `0x0009` |
| `0x000A` | `0x000B` |
| 其它 | `cmd + 1` |

每个命令后面紧跟它自己的读帧，中间不插入别的命令：主机写帧发命令，从机在 CS 上升沿算好 `cmd+1`，下一次 CS 拉低（读帧）就把它发出去。

## 四、目录

```text
exp3/
├─ master_stm32/                  Keil 主机工程（双击 Exp3_SPI.uvprojx）
│  ├─ Exp3_SPI.uvprojx / .uvoptx
│  ├─ Exp3_SPI.hex                已编译好的固件
│  ├─ CMSIS/  FWLIB/  STARTUP/    标准外设库
│  ├─ USER/Src/main.c             循环输出自定义字符
│  └─ HARDWARE/
│     ├─ SPI/spi.c, spi.h         ★ 引脚宏定义 + 引脚初始化 + 16 位收发
│     └─ DELAY/delay.c, delay.h   SysTick 微秒延时
├─ rtl/spi_slave.v                ★ 从机（Quartus 顶层，也是仿真里的从机）
├─ cpld/                          Quartus 工程
│  ├─ Exp3_CPLD_Slave.qpf / .qsf
│  └─ Exp3_CPLD_Slave.sdc         50 MHz 时钟约束
├─ tb/                            ModelSim 仿真
│  ├─ spi_master.v                主机模型（内容自加 1）
│  ├─ spi_top.v                   顶层：主机 + 从机连线
│  └─ tb_spi_top.v                testbench：时钟 + 打印
├─ sim/                           exp3.mpf、run_sim.bat、run_gui.bat、spi_wave.do、sim_result.txt
├─ images/                        wave_overview / wave_frame / wave_response
├─ 教程-零基础完成SPI通信.md
├─ 任务目标-SPI主从通信.txt
└─ 软件SPI通信.pdf
```

只有 4 个源文件是我们要写的：`spi.c`、`spi.h`、`main.c`、`spi_slave.v`（外加 3 个仿真文件）。

## 五、从机：`rtl/spi_slave.v`

整个从机 40 行有效代码，三段：

```verilog
// 1. 打一拍，和原信号比较得到边沿脉冲
always @(posedge clk) begin
    cs_tmp  <= cs;
    sck_tmp <= sck;
end
wire cs_fall  =  cs_tmp & ~cs;
wire cs_rise  = ~cs_tmp &  cs;
wire sck_fall =  sck_tmp & ~sck;
wire sck_rise = ~sck_tmp &  sck;
```

```verilog
// 2. 帧首装数据，SCK 边沿收发
if (cs_fall) begin
    shifter_in  <= 16'h0000;
    shifter_out <= tx_dat;              // 装上写帧算好的 cmd+1
    bit_cnt     <= 5'd0;
end
else begin
    if (sck_fall && bit_cnt < 16) begin
        shifter_in <= {shifter_in[14:0], mosi};   // 收一位
        bit_cnt    <= bit_cnt + 1'b1;
    end
    if (sck_rise && bit_cnt < 16) begin
        shifter_out <= {shifter_out[14:0], 1'b0}; // 移一位，MISO 自动换下一位
    end
end
```

```verilog
// 3. 帧尾锁存命令，并立刻算出响应 cmd+1
if (cs_rise) begin
    rx_dat <= shifter_in;
    tx_dat <= shifter_in + 16'd1;
end
```

`miso` 直接就是 `shifter_out[15]`。寄存器都给了初值，MAX II 上电为 0，所以不需要复位脚。

## 六、主机：`master_stm32/HARDWARE/SPI/`

命名和结构与课件第 3～4 页一致：`SPI_GPIO_BANK` / `SPI_Pin_MOSI` / `SPI_MOSI_1` …，函数拆成 `SPI_WriteData()`、`SPI_ReadData()` 和带 CS 帧的 `SPI_WriteMsg()`、`SPI_ReadMsg()`。换板只改 `spi.h` 里的宏。

```c
#define SPI_GPIO_BANK   GPIOC
#define SPI_Pin_MOSI    GPIO_Pin_15
#define SPI_Pin_MISO    GPIO_Pin_0
#define SPI_Pin_CS      GPIO_Pin_13
#define SPI_Pin_SCK     GPIO_Pin_14
#define SPI_MOSI_1      GPIO_SetBits(SPI_GPIO_BANK, SPI_Pin_MOSI)
#define SPI_SCK_0       GPIO_ResetBits(SPI_GPIO_BANK, SPI_Pin_SCK)
#define SPI_MISO        GPIO_ReadInputDataBit(SPI_MISO_BANK, SPI_Pin_MISO)
```

课件的四根线都在 GPIOA，本实验 CS/SCK/MOSI 在 GPIOC、MISO 在 GPIOA，所以多了一个 `SPI_MISO_BANK` 宏；其它名字保持原样。课件代码没有延时，这里在每步之间加了 `SPI_DELAY_US = 2`（SCK 约 200 kHz），否则 CPLD 采不稳。

**写函数和读函数是分开的**（这是课件第 3 页的结构，比把收发合在一个函数里直观）：

```c
void SPI_WriteData(uint16_t Data)
{
    unsigned char i;
    for (i = 16; i > 0; i--) {
        if (Data & 0x8000) SPI_MOSI_1; else SPI_MOSI_0;  // 先摆数据
        delay_us(SPI_DELAY_US);
        SPI_SCK_0;  delay_us(SPI_DELAY_US);              // 下降沿：从机采样
        SPI_SCK_1;  delay_us(SPI_DELAY_US);              // 上升沿：从机移位
        Data <<= 1;
    }
}

uint16_t SPI_ReadData(void)
{
    unsigned char i;
    unsigned char rxd;
    uint16_t Data = 0;
    for (i = 16; i > 0; i--) {
        Data <<= 1;
        rxd = SPI_MISO;
        if (rxd == 1) Data |= 0x01;                      // 读 MISO
        SPI_SCK_0;  delay_us(SPI_DELAY_US);
        SPI_SCK_1;  delay_us(SPI_DELAY_US);
    }
    return Data;
}
```

`SPI_WriteMsg()` / `SPI_ReadMsg()` 各自拉低一次 CS、走一帧、再拉高 CS；课件从机要的 `0x789A` 帧头在代码里保留但注释掉了（本实验 CPLD 只认 16 位）。早期把读写合在一起的版本 `SPI_WriteRead()` 整段保留为注释，方便对照。

`main.c` 就是课件要求的“输出字符”：

```c
const u16 CHAR_TAB[] = { 0x0000, 0x0004, 0x0008, 0x000A, 0x0055, 0x00AA };

while (1) {
    g_tx = CHAR_TAB[i];
    SPI_WriteMsg(g_tx, 1);      // 写一帧：发出这个字符
    SPI_ReadMsg(&g_rx, 1);      // 读一帧：收回上一条字符的响应
    i = (i + 1) % 6;
    delay_ms(200);
}
```

编译结果：**0 error、0 warning**，代码 1.46 KB + 常量 0.28 KB，RAM 约 1.7 KB。

## 七、仿真

主机模型 `tb/spi_master.v` 和 C 代码结构一致：`SPI_WriteMsg()` 写一帧、`SPI_ReadMsg()` 紧跟一帧读，任务名也对应 `SPI_WriteData()` / `SPI_ReadData()`。`spi_top.v` 把主机和从机连起来。

```text
exp3\sim\run_sim.bat      命令行：编译 + 跑 12 条命令 + 逐条检查响应
exp3\sim\run_gui.bat      图形界面：编译 + 打波形窗口
```

运行结果：

```text
frame  0 : cmd=0000   master_rx=0001   expect=0001   OK
frame  1 : cmd=0001   master_rx=0002   expect=0002   OK
frame  2 : cmd=0002   master_rx=0003   expect=0003   OK
...
frame 11 : cmd=000b   master_rx=000c   expect=000c   OK
RESULT: PASS - 12 frames checked, 0 errors
```

每条命令 `master_rx == cmd + 1`，响应就在紧跟的读帧里拿到，没有隔着别的命令。完整记录见 [`sim/sim_result.txt`](sim/sim_result.txt)，仿真到 3200 µs 结束，`vlog` 0 error 0 warning。

## 八、波形

### 8.1 总览：12 条命令，每条写一帧 + 读一帧

![总览](images/wave_overview.png)

`cs` 一共拉低 **24 次**（12 个写帧 + 12 个读帧，每次 68 µs）；`cmd_now` 从 `0000` 加到 `000B`；`rx_dat` 在每个读帧结束时变成 `cmd+1`，即 `0001 / 0002 / … / 000C`。`resp_valid` 每个读帧末尾给一个高脉冲，testbench 就在这个时刻检查响应。

### 8.2 一条命令的两帧

![单帧](images/wave_frame.png)

以第 1 条命令 `0000` 为例：写帧 `cs` 低 68 µs、`sck` 16 个周期，`mosi` 上是 `0000` 的位序；写帧结束从机锁存命令并算出 `0001`；紧接着的读帧 `cs` 再低 68 µs，`shifter_out` 把 `0001` 一位一位移到 MISO，`rx_dat` 在帧尾变成 `0001`。`bit_cnt` 每帧都从 0 数到 16。

### 8.3 命令与响应逐条对应

![命令响应](images/wave_response.png)

`resp_valid` 的每个脉冲对应一条命令的响应到位：`cmd_now=0000 → rx_dat=0001`、`cmd_now=0001 → rx_dat=0002`。响应就在写帧之后的那一个读帧里，不再隔着别的命令。

## 九、上板

1. Quartus 打开 `cpld/Exp3_CPLD_Slave.qpf` → 核对 `clk` 引脚 → `Start Compilation` → Programmer 里烧 `.pof`（JTAG）；
2. 按第二节的表连 4 根线 + GND；
3. Keil 打开 `master_stm32/Exp3_SPI.uvprojx` → `Build`（0 error）→ 下载；
4. Keil 里 `Debug` 运行，把 `g_tx`、`g_rx` 加到 Watch 窗口：`g_tx` 每 200 ms 变一次，`g_rx` 就是刚写字符的 `+1` 响应。

| 现象 | 原因 |
| --- | --- |
| `g_rx` 一直是 `FFFF` | MISO 没接 / CPLD 没上电 / 没共地 |
| `g_rx` 一直是 `0000` | `CS`、`SCK` 没到从机，或 MISO 被拉低 |
| `g_rx` 不是 `g_tx+1` | `spi_slave.v` 里的 `tx_dat <= shifter_in + 16'd1` 被改掉了，或读帧没紧跟写帧 |

## 十、结论

1. 主机用 4 个 GPIO 实现了 16 位、MSB first、SCK 空闲高的 SPI 时序，能连续输出自定义字符并收回从机数据；
2. 从机用打一拍的方式得到 `cs`/`sck` 的边沿脉冲，在 SCK 两个边沿上同时收发，在 CS 上升沿锁存命令并立即算出 `cmd+1`；
3. 仿真 12 条命令：每条的 `master_rx` 都等于 `cmd+1`（`RESULT: PASS - 12 frames checked, 0 errors`），证明**每个命令都拿到了自己的响应**；
4. Quartus 综合 59/240 逻辑单元（25%），50 MHz 下 setup 裕量 +11.0 ns。

## 十一、备注

- 本实验按你的要求在写帧结束就把响应算成 `cmd+1`，读帧紧跟写帧；这样每个命令都有自己对应的回复，不再出现“隔一条命令才回”的情况。
- 课件第 9 页提到“`cs` 和 `cs_tmp` 之间设计延迟，以确保……”：本实验把这个延迟做在主机侧——`CS` 拉低后先等半个周期再发第一个 SCK，从机有充分时间装载 `shifter_out`。
- 从机没有复位脚：寄存器写了初值，MAX II 上电即为 0，`ModelSim` 也从 0 开始。
- 源文件编码：**全部 UTF-8，无 BOM**，仓库和工作区一致，git 不做任何转码。
  - Quartus 17.1 的编辑器本身按 UTF-8 解码，UTF-8 中文注释显示正常；
  - ModelSim SE-64 10.6e 启动时 Tcl 编码是 `iso8859-1`（不是 cp936），默认会把中文显示成 `¡£` 这类乱码，因此 `sim/modelsim.tcl` 里设置了 `PrefSource(encoding) = "utf-8"` 和 `encoding system utf-8`。**用 `run_sim.bat` / `run_gui.bat` / `open_project.bat` 启动**（它们会先 `cd` 到 `sim`，ModelSim 启动时会自动加载这个文件）；如果直接双击 ModelSim 图标，则需要设环境变量 `MODELSIM_TCL` 指向 `exp3\sim\modelsim.tcl`；
  - **绝对不要加 BOM**：ModelSim 的 `vlog` 会把 BOM 当非法字符，报 `vlog-13067 ... non-printable character 0xef`，编译失败；
  - `.c` / `.h` 保持原样，Keil 里用 UTF-8 打开；
  - 自查：`python tools/rtl_encoding.py check`（应全部 `utf-8`），`fix` 可把 GBK/BOM 的转回来。
- `Exp3_SPI.hex` 可直接烧；重新编译会覆盖它。`exp3.mpf` 被 ModelSim 打开一次后会写回绝对路径，需要时运行 `sim\make_project.bat` 重新生成。
