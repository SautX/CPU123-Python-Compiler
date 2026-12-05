`timescale 1ns/1ps

module dsp_unit (

    input wire clk,
    input wire reset,

    input wire clear,
    input wire mac_en,

    input wire signed [31:0] a,
    input wire signed [31:0] b,

    output reg signed [63:0] accumulator

);

    wire signed [63:0] product;

    assign product = a * b;

    always @(posedge clk) begin

        if (reset) begin

            accumulator <= 64'sd0;

        end

        else if (clear) begin

            accumulator <= 64'sd0;

        end

        else if (mac_en) begin

            accumulator <= accumulator + product;

        end

    end

endmodule