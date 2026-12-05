`timescale 1ns/1ps

module tb_alu;

    reg [31:0] a;
    reg [31:0] b;
    reg [3:0] alu_op;

    wire [31:0] result;
    wire zero;
    wire carry;
    wire overflow;

    integer passed;
    integer failed;

    // Instantiate ALU
    alu dut (
        .a(a),
        .b(b),
        .alu_op(alu_op),
        .result(result),
        .zero(zero),
        .carry(carry),
        .overflow(overflow)
    );

    task check_result;
        input [31:0] expected;
        input [200*8-1:0] test_name;

        begin
            #10;

            if (result === expected) begin
                $display("PASS: %0s | Result = %0d",
                         test_name, result);
                passed = passed + 1;
            end else begin
                $display("FAIL: %0s | Expected = %0d, Got = %0d",
                         test_name, expected, result);
                failed = failed + 1;
            end
        end
    endtask

    initial begin
        $dumpfile("tb_alu.vcd");
        $dumpvars(0, tb_alu);

        passed = 0;
        failed = 0;

        $display("--------------------------------");
        $display("          ALU TESTBENCH          ");
        $display("--------------------------------");

        // ADD: 10 + 5 = 15
        a = 32'd10;
        b = 32'd5;
        alu_op = 4'd0;
        check_result(32'd15, "ADD");

        // SUB: 10 - 5 = 5
        a = 32'd10;
        b = 32'd5;
        alu_op = 4'd1;
        check_result(32'd5, "SUB");

        // AND
        a = 32'h0000000F;
        b = 32'h00000003;
        alu_op = 4'd2;
        check_result(32'h00000003, "AND");

        // OR
        a = 32'h0000000F;
        b = 32'h00000030;
        alu_op = 4'd3;
        check_result(32'h0000003F, "OR");

        // XOR
        a = 32'h0000000F;
        b = 32'h00000003;
        alu_op = 4'd4;
        check_result(32'h0000000C, "XOR");

        // Shift left: 3 << 2 = 12
        a = 32'd3;
        b = 32'd2;
        alu_op = 4'd5;
        check_result(32'd12, "SHIFT LEFT");

        // Shift right: 16 >> 2 = 4
        a = 32'd16;
        b = 32'd2;
        alu_op = 4'd6;
        check_result(32'd4, "SHIFT RIGHT");

        // Signed comparison: 5 < 10 = 1
        a = 32'd5;
        b = 32'd10;
        alu_op = 4'd7;
        check_result(32'd1, "SIGNED LESS THAN");

        // PASS operation
        a = 32'd100;
        b = 32'd25;
        alu_op = 4'd8;
        check_result(32'd25, "PASS B");

        $display("--------------------------------");
        $display("ALU TEST SUMMARY");
        $display("Passed : %0d", passed);
        $display("Failed : %0d", failed);
        $display("--------------------------------");

        if (failed == 0)
            $display("ALU TEST PASSED");
        else
            $display("ALU TEST FAILED");

        $finish;
    end

endmodule