`timescale 1ns/1ps

module control_unit (

    input wire [7:0] opcode,

    output reg reg_write,
    output reg mem_write,
    output reg mem_to_reg,
    output reg alu_src_imm,

    output reg halt,
    output reg branch,
    output reg dsp_en,

    output reg [3:0] alu_op

);

    // CPU123 opcode definitions

    localparam OP_NOP   = 8'h00;
    localparam OP_HALT  = 8'h01;
    localparam OP_LOADI = 8'h02;
    localparam OP_MOV   = 8'h03;

    localparam OP_ADD   = 8'h10;
    localparam OP_SUB   = 8'h11;
    localparam OP_AND   = 8'h12;
    localparam OP_OR    = 8'h13;
    localparam OP_XOR   = 8'h14;
    localparam OP_SHL   = 8'h15;
    localparam OP_SHR   = 8'h16;

    localparam OP_LOAD  = 8'h20;
    localparam OP_STORE = 8'h21;

    localparam OP_JMP   = 8'h30;
    localparam OP_BEQZ  = 8'h31;

    localparam OP_MAC   = 8'h60;

    // ALU operation definitions

    localparam ALU_ADD  = 4'h0;
    localparam ALU_SUB  = 4'h1;
    localparam ALU_AND  = 4'h2;
    localparam ALU_OR   = 4'h3;
    localparam ALU_XOR  = 4'h4;
    localparam ALU_SLL  = 4'h5;
    localparam ALU_SRL  = 4'h6;
    localparam ALU_PASS = 4'h8;

    always @(*) begin

        reg_write = 1'b0;
        mem_write = 1'b0;
        mem_to_reg = 1'b0;
        alu_src_imm = 1'b0;

        halt = 1'b0;
        branch = 1'b0;
        dsp_en = 1'b0;

        alu_op = ALU_ADD;

        case (opcode)

            OP_NOP: begin
            end

            OP_HALT: begin
                halt = 1'b1;
            end

            OP_LOADI: begin
                reg_write = 1'b1;
                alu_src_imm = 1'b1;
                alu_op = ALU_PASS;
            end

            OP_MOV: begin
                reg_write = 1'b1;
                alu_op = ALU_PASS;
            end

            OP_ADD: begin
                reg_write = 1'b1;
                alu_op = ALU_ADD;
            end

            OP_SUB: begin
                reg_write = 1'b1;
                alu_op = ALU_SUB;
            end

            OP_AND: begin
                reg_write = 1'b1;
                alu_op = ALU_AND;
            end

            OP_OR: begin
                reg_write = 1'b1;
                alu_op = ALU_OR;
            end

            OP_XOR: begin
                reg_write = 1'b1;
                alu_op = ALU_XOR;
            end

            OP_SHL: begin
                reg_write = 1'b1;
                alu_op = ALU_SLL;
            end

            OP_SHR: begin
                reg_write = 1'b1;
                alu_op = ALU_SRL;
            end

            OP_LOAD: begin
                reg_write = 1'b1;
                mem_to_reg = 1'b1;
            end

            OP_STORE: begin
                mem_write = 1'b1;
            end

            OP_JMP: begin
                branch = 1'b1;
            end

            OP_BEQZ: begin
                branch = 1'b1;
            end

            OP_MAC: begin
                dsp_en = 1'b1;
            end

            default: begin
                // Unknown opcode: no operation.
            end

        endcase

    end

endmodule