`timescale 1ns/1ps

module instruction_memory #(

    parameter DEPTH = 256

)(

    input wire [15:0] address,

    output wire [23:0] instruction

);

    reg [23:0] mem [0:DEPTH-1];

    // HALT is returned for an out-of-range address.

    assign instruction =
        (address < DEPTH)
        ? mem[address]
        : 24'h010000;

endmodule


module data_memory #(

    parameter DEPTH = 256

)(

    input wire clk,

    input wire we,

    input wire [31:0] address,

    input wire [31:0] write_data,

    output wire [31:0] read_data

);

    reg [31:0] mem [0:DEPTH-1];

    wire [31:0] word_address;

    assign word_address = address >> 2;

    assign read_data =
        (word_address < DEPTH)
        ? mem[word_address]
        : 32'b0;

    always @(posedge clk) begin

        if (we && word_address < DEPTH) begin

            mem[word_address] <= write_data;

        end

    end

endmodule