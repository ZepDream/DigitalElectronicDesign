`timescale 1ns / 1ps
//=============================================================================
// spi_master.v —— 仿真用的 SPI 主机模型（真机的主机是 STM32，不用综合这个）
//
//   和 Keil 里的 C 代码一一对应：
//       SPI_WriteMsg(cmd, 1)  → 写一帧，把命令发给从机
//       SPI_ReadMsg(&rx, 1)   → 紧接着读一帧，把这条命令的响应读回来
//   每个命令后面紧跟它自己的读帧，中间不插入别的命令。
//
//   从机响应规则：cmd + 1。例如 0000→0001、0004→0005、000A→000B。
//   位级时序：16 位、MSB first、SCK 空闲高、下降沿采样，半周期 2 us。
//=============================================================================
module spi_master #(
    parameter HALF_NS = 2000,       // 半个 SCK 周期 = 2 us，SCK 约 200 kHz
    parameter GAP_NS  = 20000,      // 帧间 CS 高电平 20 us
    parameter FRAMES  = 12          // 一共测试多少个命令
)(
    input  wire       miso,
    output reg        cs,
    output reg        sck,
    output reg        mosi,
    output reg [15:0] tx_dat,       // 当前命令（每轮自加 1）
    output reg [15:0] rx_dat,       // 当前命令对应的响应 cmd+1
    output reg        resp_valid,   // 读帧结束脉冲，testbench 用它打印/检查
    output reg [15:0] resp_cmd      // resp_valid 时锁住的命令，避免被下一轮覆盖
);

    reg [15:0] cmd_now;             // 本轮正在处理的命令
    integer    n;

    //------------------------------------------------------------------
    // 写函数：对应 C 里的 SPI_WriteData(uint16_t Data)
    //------------------------------------------------------------------
    task automatic SPI_WriteData(input [15:0] Data);
        integer k;
        begin
            for (k = 0; k < 16; k = k + 1) begin
                mosi = Data[15 - k];        // SCK 为高时摆好这一位
                #(HALF_NS);
                sck  = 1'b0;                // 下降沿：从机采样 MOSI
                #(HALF_NS);
                sck  = 1'b1;                // 上升沿：从机移位
                #(HALF_NS);
            end
        end
    endtask

    //------------------------------------------------------------------
    // 读函数：对应 C 里的 SPI_ReadData(void)
    //------------------------------------------------------------------
    task automatic SPI_ReadData(output [15:0] Data);
        integer k;
        begin
            Data = 16'h0000;
            for (k = 0; k < 16; k = k + 1) begin
                sck  = 1'b0;                // 下降沿前 MISO 已经稳定
                #(HALF_NS);
                Data = {Data[14:0], miso};  // 主机采样
                #(HALF_NS);
                sck  = 1'b1;                // 上升沿：从机送出下一位
                #(HALF_NS);
            end
        end
    endtask

    //------------------------------------------------------------------
    // 写一帧：对应 C 里的 SPI_WriteMsg(CD, ByteAmt)
    //------------------------------------------------------------------
    task automatic SPI_WriteMsg(input [15:0] CD);
        begin
            resp_valid = 1'b0;
            cs         = 1'b0;
            #(HALF_NS);
            SPI_WriteData(CD);
            mosi = 1'b0;                // 写完拉低输出
            cs   = 1'b1;                // 从机在 CS 上升沿锁存命令并算 cmd+1
            #(GAP_NS);
        end
    endtask

    //------------------------------------------------------------------
    // 读一帧：对应 C 里的 SPI_ReadMsg(Dat, ByteAmt)
    //------------------------------------------------------------------
    task automatic SPI_ReadMsg(output [15:0] Dat);
        begin
            cs = 1'b0;
            #(HALF_NS);
            SPI_ReadData(Dat);
            cs = 1'b1;
            #(GAP_NS);
            resp_cmd   = cmd_now;       // 先锁住命令，再通知 testbench
            resp_valid = 1'b1;          // 通知 testbench：响应已到
        end
    endtask

    initial begin
        cs         = 1'b1;              // 空闲：CS = 1、SCK = 1
        sck        = 1'b1;
        mosi       = 1'b0;
        tx_dat     = 16'h0000;
        rx_dat     = 16'h0000;
        resp_valid = 1'b0;
        resp_cmd   = 16'h0000;

        #100;
        for (n = 0; n < FRAMES; n = n + 1) begin
            cmd_now = tx_dat;
            SPI_WriteMsg(cmd_now);      // 写帧：发命令
            SPI_ReadMsg(rx_dat);        // 紧跟的读帧：回这条命令的响应
            if (n < FRAMES - 1)
                tx_dat = tx_dat + 16'd1;
        end
        // 发完 FRAMES 个命令后保持空闲
    end

endmodule
