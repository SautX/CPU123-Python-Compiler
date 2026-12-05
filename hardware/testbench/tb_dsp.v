`timescale 1ns/1ps

module tb_dsp;

    reg clk;
    reg reset;
    reg clear;
    reg mac_enable;

    reg signed [31:0] operand_a;
    reg signed [31:0] operand_b;

    wire signed [63:0] accumulator;

    integer passed;
    integer failed;

    // Instantiate DSP unit
    dsp_unit dut (
        .clk(clk),
        .reset(reset),
        .clear(clear),
        .mac_enable(mac_enable),
        .operand_a(operand_a),
        .operand_b(operand_b),
        .accumulator(accumulator)
    );

    // Clock generation
    always #5 clk = ~clk;

    task check_accumulator;
        input signed [63:0] expected;
        input [200*8-1:0] test_name;

        begin
            @(posedge clk);
            #1;

            if (accumulator === expected) begin
                $display("PASS: %0s | Accumulator = %0d",
                         test_name, accumulator);
                passed = passed + 1;
            end else begin
                $display("FAIL: %0s | Expected = %0d, Got = %0d",
                         test_name, expected, accumulator);
                failed = failed + 1;
            end
        end
    endtask

    initial begin
        $dumpfile("tb_dsp.vcd");
        $dumpvars(0, tb_dsp);

        clk = 0;
        reset = 1;
        clear = 0;
        mac_enable = 0;

        operand_a = 0;
        operand_b = 0;

        passed = 0;
        failed = 0;

        $display("--------------------------------");
        $display("          DSP TESTBENCH          ");
        $display("--------------------------------");

        // Reset DSP
        repeat (2) @(posedge clk);
        #1 reset = 0;

        // Clear accumulator
        clear = 1;
        @(posedge clk);
        #1 clear = 0;

        check_accumulator(64'd0, "ACCUMULATOR CLEAR");

        // MAC operation 1: 5 * 4 = 20
        operand_a = 32'sd5;
        operand_b = 32'sd4;
        mac_enable = 1;

        check_accumulator(64'd20, "MAC: 5 * 4");

        // MAC operation 2: 3 * 2 = 6
        operand_a = 32'sd3;
        operand_b = 32'sd2;

        check_accumulator(64'd26, "MAC: 20 + 3 * 2");

        // MAC operation 3: -2 * 5 = -10
        operand_a = -32'sd2;
        operand_b = 32'sd5;

        check_accumulator(64'sd16, "SIGNED MAC: 26 - 10");

        // Disable MAC and verify accumulator holds its value
        mac_enable = 0;
        operand_a = 32'sd100;
        operand_b = 32'sd100;

        repeat (2) @(posedge clk);
        #1;

        if (accumulator === 64'sd16) begin
            $display("PASS: ACCUMULATOR HOLD");
            passed = passed + 1;
        end else begin
            $display("FAIL: ACCUMULATOR HOLD");
            failed = failed + 1;
        end

        $display("--------------------------------");
        $display("DSP TEST SUMMARY");
        $display("Passed : %0d", passed);
        $display("Failed : %0d", failed);
        $display("--------------------------------");

        if (failed == 0)
            $display("DSP TEST PASSED");
        else
            $display("DSP TEST FAILED");

        $finish;
    end

endmodule