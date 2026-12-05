`timescale 1ns/1ps

module program_counter (

    input wire clk,
    input wire reset,

    input wire enable,
    input wire halt,

    input wire branch,

    input wire [15:0] branch_target,

    output reg [15:0] pc

);

    always @(posedge clk) begin

        if (reset) begin

            pc <= 16'b0;

        end

        else if (enable && !halt) begin

            if (branch) begin

                pc <= branch_target;

            end

            else begin

                pc <= pc + 16'd1;

            end

        end

    end

endmodule