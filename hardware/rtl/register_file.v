`timescale 1ns/1ps

module register_file (

    input wire clk,
    input wire reset,

    input wire we,

    input wire [3:0] ra1,
    input wire [3:0] ra2,
    input wire [3:0] wa,

    input wire [31:0] wd,

    output wire [31:0] rd1,
    output wire [31:0] rd2

);

    reg [31:0] regs [0:15];

    integer i;

    // Register R0 is always zero.

    assign rd1 =
        (ra1 == 4'd0) ? 32'b0 : regs[ra1];

    assign rd2 =
        (ra2 == 4'd0) ? 32'b0 : regs[ra2];

    always @(posedge clk) begin

        if (reset) begin

            for (i = 0; i < 16; i = i + 1) begin
                regs[i] <= 32'b0;
            end

        end

        else if (we && wa != 4'd0) begin

            regs[wa] <= wd;

        end

    end

endmodule