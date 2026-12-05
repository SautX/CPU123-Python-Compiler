`timescale 1ns/1ps

module alu (
    input  wire [31:0] a,
    input  wire [31:0] b,
    input  wire [3:0]  alu_op,

    output reg  [31:0] result,
    output wire        zero,
    output reg         carry,
    output reg         overflow
);

    localparam ALU_ADD  = 4'h0;
    localparam ALU_SUB  = 4'h1;
    localparam ALU_AND  = 4'h2;
    localparam ALU_OR   = 4'h3;
    localparam ALU_XOR  = 4'h4;
    localparam ALU_SLL  = 4'h5;
    localparam ALU_SRL  = 4'h6;
    localparam ALU_SLT  = 4'h7;
    localparam ALU_PASS = 4'h8;

    reg [32:0] wide_result;

    always @(*) begin

        result = 32'b0;
        carry = 1'b0;
        overflow = 1'b0;
        wide_result = 33'b0;

        case (alu_op)

            ALU_ADD: begin

                wide_result =
                    {1'b0, a} + {1'b0, b};

                result = wide_result[31:0];
                carry = wide_result[32];

                overflow =
                    (~(a[31] ^ b[31])) &
                    (result[31] ^ a[31]);

            end

            ALU_SUB: begin

                wide_result =
                    {1'b0, a} - {1'b0, b};

                result = wide_result[31:0];

                carry = (a >= b);

                overflow =
                    (a[31] ^ b[31]) &
                    (result[31] ^ a[31]);

            end

            ALU_AND: begin
                result = a & b;
            end

            ALU_OR: begin
                result = a | b;
            end

            ALU_XOR: begin
                result = a ^ b;
            end

            ALU_SLL: begin
                result = a << b[4:0];
            end

            ALU_SRL: begin
                result = a >> b[4:0];
            end

            ALU_SLT: begin

                result =
                    ($signed(a) < $signed(b))
                    ? 32'd1 : 32'd0;

            end

            ALU_PASS: begin
                result = b;
            end

            default: begin
                result = 32'b0;
            end

        endcase

    end

    assign zero = (result == 32'b0);

endmodule