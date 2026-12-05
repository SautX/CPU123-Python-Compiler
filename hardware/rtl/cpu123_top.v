`timescale 1ns/1ps

module cpu123_top #(

    parameter IMEM_DEPTH = 256,
    parameter DMEM_DEPTH = 256

)(

    input wire clk,
    input wire reset,

    output reg halted

);

    // ==========================================
    // OPCODE DEFINITIONS
    // ==========================================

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


    // ==========================================
    // INSTRUCTION FETCH
    // ==========================================

    wire [15:0] pc;

    wire [23:0] instruction;

    wire [7:0] opcode;

    wire [15:0] operand;

    assign opcode = instruction[23:16];

    assign operand = instruction[15:0];


    instruction_memory #(

        .DEPTH(IMEM_DEPTH)

    ) imem (

        .address(pc),

        .instruction(instruction)

    );


    // ==========================================
    // REGISTER OPERANDS
    // ==========================================

    wire [3:0] rd;
    wire [3:0] rs1;
    wire [3:0] rs2;

    assign rd  = operand[3:0];
    assign rs1 = operand[7:4];
    assign rs2 = operand[11:8];


    wire [31:0] rdata1;
    wire [31:0] rdata2;

    wire [31:0] writeback;

    wire reg_write;


    register_file rf (

        .clk(clk),
        .reset(reset),

        .we(reg_write && !halted),

        .ra1(rs1),
        .ra2(rs2),

        .wa(rd),

        .wd(writeback),

        .rd1(rdata1),
        .rd2(rdata2)

    );


    // ==========================================
    // CONTROL UNIT
    // ==========================================

    wire mem_write;
    wire mem_to_reg;
    wire alu_src_imm;

    wire halt_dec;
    wire branch_dec;
    wire dsp_en;

    wire [3:0] alu_op;


    control_unit control (

        .opcode(opcode),

        .reg_write(reg_write),
        .mem_write(mem_write),
        .mem_to_reg(mem_to_reg),
        .alu_src_imm(alu_src_imm),

        .halt(halt_dec),
        .branch(branch_dec),
        .dsp_en(dsp_en),

        .alu_op(alu_op)

    );


    // ==========================================
    // IMMEDIATE VALUE
    // ==========================================

    wire [31:0] immediate;

    assign immediate =
        {{20{operand[15]}}, operand[15:4]};


    // ==========================================
    // ALU INPUT SELECTION
    // ==========================================

    wire [31:0] alu_a;
    wire [31:0] alu_b;

    assign alu_a = rdata1;

    assign alu_b =
        (alu_src_imm || opcode == OP_MOV)
        ? (alu_src_imm ? immediate : rdata1)
        : rdata2;


    // ==========================================
    // ALU
    // ==========================================

    wire [31:0] alu_result;

    wire zero;
    wire carry;
    wire overflow;


    alu alu0 (

        .a(alu_a),
        .b(alu_b),

        .alu_op(alu_op),

        .result(alu_result),

        .zero(zero),
        .carry(carry),
        .overflow(overflow)

    );


    // ==========================================
    // DATA MEMORY
    // ==========================================

    wire [31:0] memory_address;

    wire [31:0] memory_read_data;

    wire [31:0] memory_write_data;

    wire [31:0] memory_offset;

    assign memory_offset =
        {{24{operand[15]}}, operand[15:8]};

    assign memory_address = rdata1 + memory_offset;

    assign memory_write_data = rdata2;


    data_memory #(

        .DEPTH(DMEM_DEPTH)

    ) dmem (

        .clk(clk),

        .we(mem_write && !halted),

        .address(memory_address),

        .write_data(memory_write_data),

        .read_data(memory_read_data)

    );


    // ==========================================
    // DSP UNIT
    // ==========================================

    wire signed [63:0] dsp_accumulator;

    dsp_unit dsp (

        .clk(clk),

        .reset(reset),

        .clear(1'b0),

        .mac_en(dsp_en && !halted),

        .a(rdata1),
        .b(rdata2),

        .accumulator(dsp_accumulator)

    );


    // ==========================================
    // WRITE BACK
    // ==========================================

    assign writeback =
        mem_to_reg
        ? memory_read_data
        : alu_result;


    // ==========================================
    // BRANCH CONTROL
    // ==========================================

    wire branch_taken;

    wire [15:0] branch_target;

    wire signed [15:0] jump_offset;

    wire signed [11:0] conditional_offset;

    assign jump_offset = operand;

    assign conditional_offset = operand[15:4];

    assign branch_taken =
        branch_dec &&
        (
            (opcode == OP_JMP) ||
            (
                (opcode == OP_BEQZ) &&
                (rdata1 == 32'b0)
            )
        );

    assign branch_target =
        (opcode == OP_JMP)
        ? (pc + 16'd1 + jump_offset)
        : (pc + 16'd1 + conditional_offset);


    // ==========================================
    // HALT CONTROL
    // ==========================================

    always @(posedge clk) begin

        if (reset) begin

            halted <= 1'b0;

        end

        else if (halt_dec) begin

            halted <= 1'b1;

        end

    end


    // ==========================================
    // PROGRAM COUNTER
    // ==========================================

    program_counter pc0 (

        .clk(clk),

        .reset(reset),

        .enable(!halted),

        .halt(halted || halt_dec),

        .branch(branch_taken),

        .branch_target(branch_target),

        .pc(pc)

    );

endmodule