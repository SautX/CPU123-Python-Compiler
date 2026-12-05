`timescale 1ns/1ps

module tb_cpu123;

    reg clk;
    reg reset;
    wire halted;

    integer cycle_count;

    // Instantiate CPU123 processor
    cpu123_top dut (
        .clk(clk),
        .reset(reset),
        .halted(halted)
    );

    // Clock generation: 10 ns period
    always #5 clk = ~clk;

    initial begin
        $dumpfile("tb_cpu123.vcd");
        $dumpvars(0, tb_cpu123);

        clk = 0;
        reset = 1;
        cycle_count = 0;

        // Hold reset for two clock cycles
        repeat (2) @(posedge clk);
        #1 reset = 0;

        // Load the test program into instruction memory.
        // Instruction format: 8-bit opcode + 16-bit operand.
        //
        // LOADI R1, 5
        // LOADI R2, 7
        // ADD   R3, R1, R2
        // HALT

        dut.imem.mem[0] = 24'h020051;
        dut.imem.mem[1] = 24'h020072;
        dut.imem.mem[2] = 24'h100213;
        dut.imem.mem[3] = 24'h010000;

        // Wait for processor to halt
        while (halted !== 1'b1 && cycle_count < 30) begin
            @(posedge clk);
            cycle_count = cycle_count + 1;
        end

        #2;

        $display("--------------------------------");
        $display("       CPU123 TEST RESULTS       ");
        $display("--------------------------------");
        $display("Cycles executed : %0d", cycle_count);
        $display("R1              : %0d", dut.rf.regs[1]);
        $display("R2              : %0d", dut.rf.regs[2]);
        $display("R3              : %0d", dut.rf.regs[3]);
        $display("Halted          : %b", halted);

        if (dut.rf.regs[1] == 5 &&
            dut.rf.regs[2] == 7 &&
            dut.rf.regs[3] == 12 &&
            halted == 1'b1) begin

            $display("CPU123 TEST PASSED");

        end else begin

            $display("CPU123 TEST FAILED");

        end

        $display("--------------------------------");

        $finish;
    end

    // Timeout protection
    initial begin
        #500;
        $display("ERROR: CPU123 simulation timeout.");
        $finish;
    end

endmodule