`timescale 1ns / 1ps
//=============================================================================
// tb_spi_top.v —— testbench：给时钟，跑 12 个命令，逐条检查响应是不是 cmd+1
//
//   主机每个命令都用「写一帧 + 紧跟一个读帧」完成，中间不插入别的命令。
//   从机响应规则：回 cmd + 1。
//
//   注意：$display 的内容一律用英文。ModelSim 控制台按本地代码页解码，
//   源文件里的中文注释没问题，但中文打印出来会是乱码。
//=============================================================================
module tb_spi_top;

    // 50 MHz 时钟，周期 20 ns
    reg clk = 1'b0;
    always #10 clk = ~clk;

    wire cs, sck, mosi, miso;

    spi_top dut (
        .clk  (clk),
        .cs   (cs),
        .sck  (sck),
        .mosi (mosi),
        .miso (miso)
    );

    //------------------------------------------------------------------
    // 读帧结束时 resp_valid 拉高一次，此时 rx_dat 就是当前命令的响应。
    //------------------------------------------------------------------
    integer    frame   = 0;
    integer    errors  = 0;
    reg [15:0] expected;

    always @(posedge dut.u_master.resp_valid) begin
        #100;
        expected = dut.u_master.resp_cmd + 16'd1;
        if (dut.u_master.rx_dat !== expected)
            errors = errors + 1;

        $display("frame %2d : cmd=%04h   master_rx=%04h   expect=%04h   %s",
                 frame, dut.u_master.resp_cmd, dut.u_master.rx_dat, expected,
                 (dut.u_master.rx_dat === expected) ? "OK" : "NG");
        frame = frame + 1;
    end

    initial begin
        $display("--------------------------------------------------------------");
        $display(" SPI loop-back: 16 bit, MSB first, SCK idle high, ~200 kHz");
        $display(" slave replies cmd+1 in the read frame right after each command");
        $display("--------------------------------------------------------------");
        #3_200_000;             // 12 个命令 × 2 帧 ≈ 2832 us，多留一点余量
        $display("--------------------------------------------------------------");
        $display(" RESULT: %s - %0d frames checked, %0d errors",
                 (errors == 0) ? "PASS" : "FAIL", frame, errors);
        $display("--------------------------------------------------------------");
        $finish;
    end

endmodule
