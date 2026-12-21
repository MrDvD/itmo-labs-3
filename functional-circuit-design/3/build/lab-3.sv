`timescale 1ns / 1ps

module main
(
	input wire clk,
	input wire start, reset,
	input reg[15:0] a, b,
	output reg[16:0] c,
	output reg[16:0] fictious_c,
	output wire done,
	output wire start_status,
	output reg [7:0] seg_sel,
	output reg [7:0] seg_data
);
	wire sum_start, sum_done;
	reg[15:0] sum_a, sum_b, sum_c;
	wire sum_done1, sum_done2, sum_done3;
	wire sum_start1, sum_start2, sum_start3;
	reg[15:0] sum_a1, sum_a2, sum_a3;
	reg[15:0] sum_b1, sum_b2, sum_b3;
	reg start_buf, start_buf_next;
	reg done_buf, done_buf_next;
	
	reg[31:0] mul_c;
	reg[15:0] mul_a, mul_b;
	wire mul_start, mul_done;
	
	wire sqrt_start, sqrt_done;
	wire cbrt_start, cbrt_done;
	
	reg[15:0] sqrt_x, sqrt_y;
	reg[15:0] cbrt_x, cbrt_y;
	
	reg[16:0] result_buf, result_buf_next;
	
	always @(posedge clk) begin
		result_buf <= result_buf_next;
		start_buf <= start_buf_next;
		done_buf <= done_buf_next;
	end
	
	assign done = done_buf;
	assign start_status = start_buf;
	
	always @* begin
		result_buf_next = result_buf;
		start_buf_next = start_buf;
		fictious_c = c;
		if (done) begin
			result_buf_next = c;
		end
		if (~start) begin
			start_buf_next = 1;
		end
		if (~reset) begin
			start_buf_next = 0;
		end
	end
	
	summator_pipelined sum_instance(
		.clk(clk),
		.start(sum_start),
		.done(sum_done),
		.a(sum_a), .b(sum_b),
		.c(sum_c)
	);
	multiplier_pipelined mul_instance(
		.clk(clk),
		.start(mul_start),
		.done(mul_done),
		.a(mul_a), .b(mul_b),
		.c(mul_c)
	);
	
	square_root_pipelined sqrt_instance(
		.clk(clk),
		.start(sqrt_start),
		.done(sqrt_done),
		.x(sqrt_x), .y(sqrt_y),
		
		.start_sub(sum_start1),
		.done_sub(sum_done),
		.x_sub_arg(sum_a1), .b_sub_arg(sum_b1),
		.x_sub_res(sum_c)
	);
	cubic_root_pipelined cbrt_instance(
		.clk(clk),
		.start(cbrt_start),
		.done(cbrt_done),
		.x(cbrt_x), .y(cbrt_y),
		
		.start_sub(sum_start2),
		.done_sub(sum_done),
		.x_sub_arg(sum_a2), .b_sub_arg(sum_b2),
		.x_sub_res(sum_c),
		
		.start_mul(mul_start),
		.done_mul(mul_done),
		.a_mul_arg(mul_a), .b_mul_arg(mul_b),
		.c_mul_res(mul_c)
	);
	function_result_pipelined fn_instance(
		.clk(clk),
		.start(start_buf),
		.done(done_buf_next),
		.a(~a), .b(~b),
		.c(c),
		
		.start_add(sum_start3),
		.done_add(sum_done),
		.a_add_arg(sum_a3), .b_add_arg(sum_b3),
		.c_add_res(sum_c),
		
		.start_sqrt(sqrt_start),
		.done_sqrt(sqrt_done),
		.x_sqrt_arg(sqrt_x),
		.y_sqrt_res(sqrt_y),
		
		.start_cbrt(cbrt_start),
		.done_cbrt(cbrt_done),
		.x_cbrt_arg(cbrt_x),
		.y_cbrt_res(cbrt_y)
	);
	
	multiplexer sum_ctrl(
		.a1(sum_a1), .b1(sum_b1), .a2(sum_a2), .b2(sum_b2), .a3(sum_a3), .b3(sum_b3),
		.start1(sum_start1), .start2(sum_start2), .start3(sum_start3),
		.a(sum_a), .b(sum_b),
		.start(sum_start)
	);
	
	seg_indicator inds(
		.clk(clk),
		.result(result_buf),
		.seg_sel(seg_sel),
		.seg_data(seg_data)
	);
endmodule

module sum_module_testbench;
	bit clk, start, done;
	reg [15:0] a, b, c;
	reg [15:0] idx;
	
	reg [15:0] test_data [3][10] = '{
		'{16'd2, 16'd0, 16'd8, 16'd0, 16'd65534, 16'd0, 16'd1, 16'd2346, 16'd32767, 16'd32768},
		'{16'd2, 16'd6, 16'd9, 16'd0, 16'd1, 16'd65535, 16'd0, 16'd8793, 16'd100, 16'd65436},
		'{16'd4, 16'd6, 16'd17, 16'd0, 16'd65535, 16'd65535, 16'd1, 16'd11139, 16'd32767, 16'd32768}
	};
	
	initial begin
		idx = -1;
		#5
		idx = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			a = test_data[0][idx];
			b = test_data[1][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[sum_module_testbench] #%0d: expected %0d, actual %0d", idx, test_data[2][idx], c);
		start = 0;
		#20;
		idx += 1;
	end

	summator_pipelined sum_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.a(a), .b(b),
		.c(c)
	);
endmodule

module multiply_module_testbench;
	bit clk, start, done;
	reg [15:0] a, b;
	reg [15:0] idx;
	reg [31:0] c;
	
	reg[15:0] test_args [2][10] = '{
		'{16'd2, 16'd0, 16'd8, 16'd65535, 16'd1, 16'd10, 16'd255, 16'd32768, 16'd1234, 16'd65535},
		'{16'd2, 16'd6, 16'd9, 16'd65535, 16'd1, 16'd100, 16'd256, 16'd2, 16'd5678, 16'd1}
	};
	
	reg[31:0] test_outs [10] = '{32'd4, 32'd0, 32'd72, 32'd4294836225, 32'd1, 32'd1000, 32'd65280, 32'd65536, 32'd7006652, 32'd65535};
	
	initial begin
		idx = -1;
		#5
		idx = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			a = test_args[0][idx];
			b = test_args[1][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[multiply_module_testbench] #%0d: expected %0d, actual %0d", idx, test_outs[idx], c);
		start = 0;
		#20;
		idx += 1;
	end
	
	multiplier_pipelined mul_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.a(a), .b(b),
		.c(c)
	);
endmodule

module sqrt_module_testbench;
	bit clk, start, done;
	reg [15:0] x, y;
	
	bit start_sub, done_sub;
	reg [15:0] a_sub, b_sub, c_sub;
	reg [15:0] idx;
	
	shortint test_data [2][10] = '{
    '{16'd0, 16'd1, 16'd2, 16'd3, 16'd4, 16'd9, 16'd15, 16'd16, 16'd25, 16'd65535},
    '{16'd0, 16'd1, 16'd1, 16'd1, 16'd2, 16'd3, 16'd3, 16'd4, 16'd5, 16'd255}
};
	
	initial begin
		idx = -1;
		#5
		idx = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			x = test_data[0][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[sqrt_module_testbench] #%0d: expected %0d, actual %0d", idx, test_data[1][idx], y);
		start = 0;
		#20;
		idx += 1;
	end

	square_root_pipelined sqrt_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.x(x), .y(y),
		
		.start_sub(start_sub), .done_sub(done_sub),
		.x_sub_arg(a_sub), .b_sub_arg(b_sub),
		.x_sub_res(c_sub)
	);
	
	summator_pipelined sum_instance(
		.clk(clk),
		.start(start_sub),
		.done(done_sub),
		.a(a_sub), .b(b_sub),
		.c(c_sub)
	);
endmodule

module cbrt_module_testbench;
	bit clk, start, done;
	reg [15:0] x, y;
	
	bit start_sub, done_sub;
	bit start_mul, done_mul;
	reg [15:0] a_sub, b_sub, c_sub;
	reg [15:0] a_mul, b_mul;
	reg [15:0] idx;
	reg [31:0] c_mul;
	
	reg [15:0] test_data [2][10] = '{
		'{16'd8, 16'd343, 16'd125, 16'd27, 16'd68, 16'd1, 16'd65535, 16'd512, 16'd1000, 16'd1728},
		'{16'd2, 16'd7, 16'd5, 16'd3, 16'd4, 16'd1, 16'd40, 16'd8, 16'd10, 16'd12}
	};
	
	initial begin
		idx = -1;
		#5
		idx = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(idx) begin
		if (idx < 10) begin
			start = 1;
			x = test_data[0][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[cbrt_module_testbench] #%0d: expected %0d, actual %0d", idx, test_data[1][idx], y);
		start = 0;
		#20;
		idx += 1;
	end
	
	cubic_root_pipelined cbrt_instance(
		.clk(clk),
		.start(start),
		.done(done),
		.x(x), .y(y),
		
		.start_sub(start_sub), .done_sub(done_sub),
		.x_sub_arg(a_sub), .b_sub_arg(b_sub),
		.x_sub_res(c_sub),
		
		.start_mul(start_mul), .done_mul(done_mul),
		.a_mul_arg(a_mul), .b_mul_arg(b_mul),
		.c_mul_res(c_mul)
	);
	
	summator_pipelined sum_instance(
		.clk(clk),
		.start(start_sub),
		.done(done_sub),
		.a(a_sub), .b(b_sub),
		.c(c_sub)
	);
	
	multiplier_pipelined mul_instance(
		.clk(clk),
		.start(start_mul),
		.done(done_mul),
		.a(a_mul), .b(b_mul),
		.c(c_mul)
	);
endmodule

module function_result_testbench;
	bit clk, start, done, reset;
	reg [15:0] a, b, c;
	reg [15:0] idx;
	
	reg [15:0] test_data [3][10] = '{
		'{16'd8, 16'd512, 16'd0, 16'd65535, 16'd65535, 16'd27, 16'd1, 16'd1000, 16'd2, 16'd65535},
		'{16'd4, 16'd49, 16'd1, 16'd65535, 16'd0, 16'd16, 16'd0, 16'd10000, 16'd2, 16'd1},
		'{16'd4, 16'd15, 16'd1, 16'd295, 16'd40, 16'd7, 16'd1, 16'd110, 16'd2, 16'd41}
	};
	
	initial begin
		idx = -1;
		#5
		idx = 0;
	end
	
	always #10 clk = ~clk;
	
	always @(idx) begin		
		if (idx < 10) begin
			start = 1;
			reset = 0;
			a = test_data[0][idx];
			b = test_data[1][idx];
		end
	end
	
	always @(posedge done) begin
		$display("[function_module_testbench] #%0d: expected %0d, actual %0d", idx, test_data[2][idx], c);
		reset = 1;
		start = 0;
		#20;
		idx += 1;
	end
	
	main test_main(
		.clk(clk), .start(~start), .reset(~reset), .done(done),
		.a(~a), .b(~b), .c(c)
	);
endmodule

module summator_pipelined
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a, b,
	output reg [15:0] c
);
	reg [15:0] c_buf, c_buf_next, c_res;
	bit done_q, done_next;
	
	assign c_res = a + b;
	assign c = c_buf;
	assign done = done_q;
	
	always @(posedge clk) begin
		c_buf <= c_buf_next;
		done_q <= done_next;
	end
	
	always @* begin
		c_buf_next = c_buf;
		done_next = 1'b0;
		if (start) begin
			c_buf_next = c_res;
			done_next = 1'b1;
		end
	end
endmodule

module mult_stage #(
	parameter int STAGE_IDX = 0
) (
	input wire clk,
	input wire valid_in,
	input reg [15:0] a_in,
	input reg [15:0] b_in,
	input reg [31:0] part_res_in,
	output bit valid_out,
	output reg [15:0] a_out,
	output reg [15:0] b_out,
	output reg [31:0] part_res_out
);
	reg [31:0] part_res_out_next;
	
	always @* begin
		if (b_in[STAGE_IDX]) begin
			part_res_out_next = part_res_in + ({16'b0, a_in} << STAGE_IDX);
		end else begin
			part_res_out_next = part_res_in;
		end
	end

	always @(posedge clk) begin
		valid_out <= valid_in;
		a_out <= a_in;
		b_out <= b_in;
		part_res_out <= part_res_out_next;
	end
endmodule

module multiplier_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a,
	input reg [15:0] b,
	output reg [31:0] c
);
	reg valid_bus [0:16];
	reg [15:0] a_bus [0:16];
	reg [15:0] b_bus [0:16];
	reg [31:0] part_res_bus [0:16];

	assign valid_bus[0] = start;
	assign a_bus[0] = a;
	assign b_bus[0] = b;
	assign part_res_bus[0] = 32'b0;
	assign done = valid_bus[16];
	assign c = (valid_bus[16] ? part_res_bus[16] : 32'b0);

	genvar i;
	generate
		for (i = 0; i < 16; i++) begin : mul_stage_loop
			mult_stage #(
				.STAGE_IDX(i)
			) u_stage (
				.clk(clk),
				.valid_in(valid_bus[i]),
				.a_in(a_bus[i]),
				.b_in(b_bus[i]),
				.part_res_in(part_res_bus[i]),
				.valid_out(valid_bus[i+1]),
				.a_out(a_bus[i+1]),
				.b_out(b_bus[i+1]),
				.part_res_out(part_res_bus[i+1])
			);
		end
	endgenerate
endmodule

module sqrt_minor_stage0 (
	input  logic        clk,
	input  logic        rst_n,
	input  logic        stall_in,      // downstream cannot accept (x_out, y_out, valid_out)
	output logic        stall_out,     // this stage cannot accept (x_in, y_in, valid_in)
	input  logic        valid_in,
	input  logic [15:0] x_in,
	input  logic [15:0] y_in,
	output logic        valid_out,
	output logic [15:0] x_out,
	output logic [15:0] y_out
);
	// Can accept new input if output register is empty OR downstream accepts it this cycle.
	wire accept_in = !valid_out || !stall_in;
	assign stall_out = !accept_in;

	always @(posedge clk) begin
		if (!rst_n) begin
			valid_out <= 1'b0;
			x_out     <= 16'b0;
			y_out     <= 16'b0;
		end else if (accept_in) begin
			valid_out <= valid_in;
			x_out     <= x_in;
			y_out     <= (y_in >> 1);
		end
		// When !accept_in (valid_out && stall_in): HOLD everything. No bubble injected.
	end
endmodule

module sqrt_minor_stage1 #(
	parameter logic [15:0] M_MASK = 16'h4000
) (
	input  logic        clk,
	input  logic        rst_n,
	input  logic        stall_in,      // downstream cannot accept (x_out, y_out, valid_out)
	output logic        stall_out,     // this stage cannot accept new input
	input  logic        valid_in,
	input  logic [15:0] x_in,
	input  logic [15:0] y_in,
	output logic        valid_out,
	output logic [15:0] x_out,
	output logic [15:0] y_out,
	output logic        start_sub,
	input  logic        done_sub,
	output logic [15:0] x_sub_arg,
	output logic [15:0] b_sub_arg,
	input  logic [15:0] x_sub_res
);
	typedef enum logic [1:0] {
		IDLE,
		SUB_WAIT,
		HOLD_OUT
	} state_t;

	state_t st, st_next;
	logic [15:0] b_cand, b_hold, x_hold, y_hold;
	logic need_sub;
	logic out_can_accept;

	assign b_cand         = y_in | M_MASK;
	assign need_sub       = valid_in && (x_in >= b_cand);
	assign out_can_accept = !valid_out || !stall_in;

	// Can accept a new input only when IDLE and output buffer won't block the fast path.
	assign stall_out = (st != IDLE) || (valid_out && stall_in);

	always_comb begin
		st_next   = st;
		start_sub = 1'b0;
		x_sub_arg = x_hold;
		b_sub_arg = -b_hold;

		case (st)
			IDLE: begin
				if (valid_in && out_can_accept && need_sub) begin
					start_sub = 1'b1;
					st_next   = SUB_WAIT;
				end
			end

			SUB_WAIT: begin
				start_sub = 1'b1;
				if (done_sub) begin
					st_next = stall_in ? HOLD_OUT : IDLE;
				end
			end

			HOLD_OUT: begin
				if (!stall_in) begin
					st_next = IDLE;
				end
			end

			default: st_next = IDLE;
		endcase
	end

	always @(posedge clk) begin
		if (!rst_n) begin
			st        <= IDLE;
			valid_out <= 1'b0;
			x_out     <= 16'b0;
			y_out     <= 16'b0;
			x_hold    <= 16'b0;
			y_hold    <= 16'b0;
			b_hold    <= 16'b0;
		end else begin
			st <= st_next;

			// Clear valid_out when downstream consumes it and no new result is produced.
			if (valid_out && !stall_in) begin
				valid_out <= 1'b0;
			end

			case (st)
				IDLE: begin
					if (valid_in && out_can_accept) begin
						x_hold <= x_in;
						y_hold <= y_in;
						b_hold <= b_cand;
						if (!need_sub) begin
							x_out     <= x_in;
							y_out     <= y_in;
							valid_out <= 1'b1;
						end
					end
				end

				SUB_WAIT: begin
					if (done_sub) begin
						// Only overwrite output if we aren't currently holding an unconsumed output.
						if (out_can_accept) begin
							x_out     <= x_sub_res;
							y_out     <= b_hold;
							valid_out <= 1'b1;
						end
					end
				end

				HOLD_OUT: begin
					// Output registers stay frozen until !stall_in.
				end
			endcase
		end
	end
endmodule

module sqrt_major_stage #(
	parameter reg [15:0] M_MASK = 16'h4000
) (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res
);
	reg u0_valid;
	reg [15:0] u0_x;
	reg [15:0] u0_y;
	bit u1_stall_out;

	sqrt_minor_stage0 u_mu0 (
		.clk(clk),
		.stall_in(u1_stall_out),
		.stall_out(stall_out),
		.valid_in(valid_in),
		.x_in(x_in),
		.y_in(y_in),
		.valid_out(u0_valid),
		.x_out(u0_x),
		.y_out(u0_y)
	);

	sqrt_minor_stage1 #(
		.M_MASK(M_MASK)
	) u_mu1 (
		.clk(clk),
		.stall_in(stall_in),
		.stall_out(u1_stall_out),
		.valid_in(u0_valid),
		.x_in(u0_x),
		.y_in(u0_y),
		.valid_out(valid_out),
		.x_out(x_out),
		.y_out(y_out),
		.start_sub(start_sub),
		.done_sub(done_sub),
		.x_sub_arg(x_sub_arg),
		.b_sub_arg(b_sub_arg),
		.x_sub_res(x_sub_res)
	);
endmodule

module sum_mutex (
	input wire clk,
	input wire req [0:7],
	input wire [15:0] req_a [0:7],
	input wire [15:0] req_b [0:7],
	output bit start_sum,
	output reg [15:0] a_sum_arg,
	output reg [15:0] b_sum_arg,
	input wire done_sum,
	output bit stage_done_sum [0:7]
);
	typedef enum bit {
		FREE,
		BUSY
	} state_t;

	state_t state, state_next;
	reg [2:0] owner, owner_next;
	reg [15:0] held_a, held_a_next;
	reg [15:0] held_b, held_b_next;

	always @(posedge clk) begin
		state <= state_next;
		owner <= owner_next;
		held_a <= held_a_next;
		held_b <= held_b_next;
	end

	always @* begin
		state_next = state;
		owner_next = owner;
		held_a_next = held_a;
		held_b_next = held_b;

		start_sum = 1'b0;
		a_sum_arg = 16'b0;
		b_sum_arg = 16'b0;

		for (int k = 0; k < 8; k++) begin
			stage_done_sum[k] = 1'b0;
		end

		case (state)
			FREE: begin
				for (int k = 7; k >= 0; k--) begin
					if (req[k] && !start_sum) begin
						start_sum = 1'b1;
						a_sum_arg = req_a[k];
						b_sum_arg = req_b[k];
						owner_next = k[2:0];
						held_a_next = req_a[k];
						held_b_next = req_b[k];
						state_next = BUSY;
					end
				end
			end

			BUSY: begin
				a_sum_arg = held_a;
				b_sum_arg = held_b;
				if (done_sum) begin
					stage_done_sum[owner] = 1'b1;
					state_next = FREE;
				end
			end

			default: begin
				state_next = FREE;
			end
		endcase
	end
endmodule

module square_root_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,

	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res,
	
	input wire stall_in,
	output wire stall_out
);
	reg valid_bus [0:8];
	reg [15:0] x_bus [0:8];
	reg [15:0] y_bus [0:8];
	bit stall_bus [0:8];

	reg stage_start_sub [0:7];
	bit stage_done_sub [0:7];
	reg [15:0] stage_x_arg [0:7];
	reg [15:0] stage_b_arg [0:7];

	bit prev_start = 1'b0;
	always @(posedge clk) begin
		prev_start <= start;
	end
	wire start_pulse = start && !prev_start;

	assign valid_bus[0] = start_pulse;
	assign x_bus[0] = x;
	assign y_bus[0] = 16'b0;
	assign stall_bus[8] = 1'b0;

	genvar i;
	generate
		for (i = 0; i < 8; i++) begin : gen_major_stages_sqrt
			localparam reg [15:0] CUR_MASK = 16'h0001 << (14 - 2 * i);

			sqrt_major_stage #(
				.M_MASK(CUR_MASK)
			) u_major (
				.clk(clk),
				.stall_in(stall_bus[i+1]),
				.stall_out(stall_bus[i]),
				.valid_in(valid_bus[i]),
				.x_in(x_bus[i]),
				.y_in(y_bus[i]),
				.valid_out(valid_bus[i+1]),
				.x_out(x_bus[i+1]),
				.y_out(y_bus[i+1]),
				.start_sub(stage_start_sub[i]),
				.done_sub(stage_done_sub[i]),
				.x_sub_arg(stage_x_arg[i]),
				.b_sub_arg(stage_b_arg[i]),
				.x_sub_res(x_sub_res)
			);
		end
	endgenerate

	sum_mutex sub_mtx (
		.clk(clk),
		.req(stage_start_sub),
		.req_a(stage_x_arg),
		.req_b(stage_b_arg),
		.start_sum(start_sub),
		.a_sum_arg(x_sub_arg),
		.b_sum_arg(b_sub_arg),
		.done_sum(done_sub),
		.stage_done_sum(stage_done_sub)
	);

	always @* begin
		done = valid_bus[8];
		y = valid_bus[8] ? y_bus[8] : 16'b0;
	end
endmodule

module cbrt_minor_stage0 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out
);
	reg [15:0] shifted_y;

	assign shifted_y = y_in << 1;
	assign stall_out = stall_in;

	always @(posedge clk) begin
		if (!stall_in) begin
			valid_out <= valid_in;
			x_out <= x_in;
			y_out <= shifted_y;
		end else begin
			valid_out <= 1'b0;
		end
	end
endmodule

module cbrt_minor_stage1 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_mul3_out,
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	typedef enum bit [1:0] {
		WAIT_VALID,
		MUL_WAIT,
		OUTPUT
	} mul_state_t;

	mul_state_t st, st_next;
	reg [15:0] x_hold;
	reg [15:0] y_hold;

	assign stall_out = (st != WAIT_VALID);

	always @(posedge clk) begin
		st <= st_next;
	end

	always @* begin
		st_next = st;
		start_mul = 1'b0;
		a_mul_arg = 16'd3;
		b_mul_arg = y_hold;

		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					a_mul_arg = 16'd3;
					b_mul_arg = y_in;
					start_mul = 1'b1;
					st_next = MUL_WAIT;
				end
			end

			MUL_WAIT: begin
				start_mul = 1'b1;
				if (done_mul) begin
					st_next = OUTPUT;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					st_next = WAIT_VALID;
				end
			end

			default: begin
				st_next = WAIT_VALID;
			end
		endcase
	end

	always @(posedge clk) begin
		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					x_hold <= x_in;
					y_hold <= y_in;
				end
			end

			MUL_WAIT: begin
				if (done_mul) begin
					x_out <= x_hold;
					y_out <= y_hold;
					b_mul3_out <= c_mul_res;
					valid_out <= 1'b1;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					valid_out <= 1'b0;
				end
			end
		endcase
	end
endmodule

module cbrt_minor_stage2 (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_mul3_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output reg [31:0] b_sq_out,
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	typedef enum bit [1:0] {
		WAIT_VALID,
		MUL_WAIT,
		OUTPUT
	} mul_state_t;

	mul_state_t st, st_next;
	reg [15:0] x_hold;
	reg [15:0] y_hold;
	reg [31:0] b_hold;

	assign stall_out = (st != WAIT_VALID);

	always @(posedge clk) begin
		st <= st_next;
	end

	always @* begin
		st_next = st;
		start_mul = 1'b0;
		a_mul_arg = b_hold[15:0];
		b_mul_arg = y_hold + 16'd1;

		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					a_mul_arg = b_mul3_in[15:0];
					b_mul_arg = y_in + 16'd1;
					start_mul = 1'b1;
					st_next = MUL_WAIT;
				end
			end

			MUL_WAIT: begin
				start_mul = 1'b1;
				if (done_mul) begin
					st_next = OUTPUT;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					st_next = WAIT_VALID;
				end
			end

			default: begin
				st_next = WAIT_VALID;
			end
		endcase
	end

	always @(posedge clk) begin
		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					x_hold <= x_in;
					y_hold <= y_in;
					b_hold <= b_mul3_in;
				end
			end

			MUL_WAIT: begin
				if (done_mul) begin
					x_out <= x_hold;
					y_out <= y_hold;
					b_sq_out <= c_mul_res;
					valid_out <= 1'b1;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					valid_out <= 1'b0;
				end
			end
		endcase
	end
endmodule

module cbrt_minor_stage3 #(
	parameter int S_VAL = 15
) (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	input reg [31:0] b_sq_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res
);
	typedef enum bit [1:0] {
		WAIT_VALID,
		SUB_WAIT,
		OUTPUT
	} sub_state_t;

	sub_state_t st, st_next;
	reg [31:0] b_shifted;
	reg [31:0] b_hold;
	reg [15:0] x_hold;
	reg [15:0] y_hold;
	reg need_sub;

	assign b_shifted = (b_sq_in + 32'd1) << S_VAL;
	assign need_sub = valid_in && ({16'b0, x_in} >= b_shifted);
	assign stall_out = (st != WAIT_VALID);

	always @(posedge clk) begin
		st <= st_next;
	end

	always @* begin
		st_next = st;
		start_sub = 1'b0;
		x_sub_arg = x_hold;
		b_sub_arg = -b_hold[15:0];

		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					if (need_sub) begin
						start_sub = 1'b1;
						st_next = SUB_WAIT;
					end else begin
						st_next = OUTPUT;
					end
				end
			end

			SUB_WAIT: begin
				start_sub = 1'b1;
				if (done_sub) begin
					st_next = OUTPUT;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					st_next = WAIT_VALID;
				end
			end

			default: begin
				st_next = WAIT_VALID;
			end
		endcase
	end

	always @(posedge clk) begin
		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					x_hold <= x_in;
					y_hold <= y_in;
					b_hold <= b_shifted;
					if (!need_sub) begin
						x_out <= x_in;
						y_out <= y_in;
						valid_out <= 1'b1;
					end
				end
			end

			SUB_WAIT: begin
				if (done_sub) begin
					x_out <= x_sub_res;
					y_out <= y_hold + 16'd1;
					valid_out <= 1'b1;
				end
			end

			OUTPUT: begin
				if (!stall_in) begin
					valid_out <= 1'b0;
				end
			end
		endcase
	end
endmodule

module cbrt_major_stage #(
	parameter int S_VAL = 15
) (
	input reg clk,
	input bit stall_in,
	output bit stall_out,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out,
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res,
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	reg u0_valid;
	reg [15:0] u0_x;
	reg [15:0] u0_y;
	bit u1_stall_out;

	reg u1_valid;
	reg [15:0] u1_x;
	reg [15:0] u1_y;
	reg [31:0] u1_b_mul3;
	bit u2_stall_out;

	reg u2_valid;
	reg [15:0] u2_x;
	reg [15:0] u2_y;
	reg [31:0] u2_b_sq;
	bit u3_stall_out;

	bit u1_start_mul;
	reg [15:0] u1_a_mul;
	reg [15:0] u1_b_mul;

	bit u2_start_mul;
	reg [15:0] u2_a_mul;
	reg [15:0] u2_b_mul;

	cbrt_minor_stage0 u_mu0 (
		.clk(clk),
		.stall_in(u1_stall_out),
		.stall_out(stall_out),
		.valid_in(valid_in),
		.x_in(x_in),
		.y_in(y_in),
		.valid_out(u0_valid),
		.x_out(u0_x),
		.y_out(u0_y)
	);

	cbrt_minor_stage1 u_mu1 (
		.clk(clk),
		.stall_in(u2_stall_out),
		.stall_out(u1_stall_out),
		.valid_in(u0_valid),
		.x_in(u0_x),
		.y_in(u0_y),
		.valid_out(u1_valid),
		.x_out(u1_x),
		.y_out(u1_y),
		.b_mul3_out(u1_b_mul3),
		.start_mul(u1_start_mul),
		.done_mul(done_mul),
		.a_mul_arg(u1_a_mul),
		.b_mul_arg(u1_b_mul),
		.c_mul_res(c_mul_res)
	);

	cbrt_minor_stage2 u_mu2 (
		.clk(clk),
		.stall_in(u3_stall_out),
		.stall_out(u2_stall_out),
		.valid_in(u1_valid),
		.x_in(u1_x),
		.y_in(u1_y),
		.b_mul3_in(u1_b_mul3),
		.valid_out(u2_valid),
		.x_out(u2_x),
		.y_out(u2_y),
		.b_sq_out(u2_b_sq),
		.start_mul(u2_start_mul),
		.done_mul(done_mul),
		.a_mul_arg(u2_a_mul),
		.b_mul_arg(u2_b_mul),
		.c_mul_res(c_mul_res)
	);

	cbrt_minor_stage3 #(
		.S_VAL(S_VAL)
	) u_mu3 (
		.clk(clk),
		.stall_in(stall_in),
		.stall_out(u3_stall_out),
		.valid_in(u2_valid),
		.x_in(u2_x),
		.y_in(u2_y),
		.b_sq_in(u2_b_sq),
		.valid_out(valid_out),
		.x_out(x_out),
		.y_out(y_out),
		.start_sub(start_sub),
		.done_sub(done_sub),
		.x_sub_arg(x_sub_arg),
		.b_sub_arg(b_sub_arg),
		.x_sub_res(x_sub_res)
	);

	always @* begin
		start_mul = 1'b0;
		a_mul_arg = 16'b0;
		b_mul_arg = 16'b0;

		if (u1_start_mul) begin
			start_mul = 1'b1;
			a_mul_arg = u1_a_mul;
			b_mul_arg = u1_b_mul;
		end
		if (u2_start_mul) begin
			start_mul = 1'b1;
			a_mul_arg = u2_a_mul;
			b_mul_arg = u2_b_mul;
		end
	end
endmodule

module cubic_root_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,

	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input reg [15:0] x_sub_res,

	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg,
	output reg [15:0] b_mul_arg,
	input reg [31:0] c_mul_res
);
	reg valid_bus [0:6];
	reg [15:0] x_bus [0:6];
	reg [15:0] y_bus [0:6];
	bit stall_bus [0:6];

	wire mtx_req [0:7];
	wire [15:0] mtx_req_a [0:7];
	wire [15:0] mtx_req_b [0:7];
	bit mtx_stage_done [0:7];

	reg stage_start_sub [0:5];
	bit stage_done_sub [0:5];
	reg [15:0] stage_x_arg [0:5];
	reg [15:0] stage_b_arg [0:5];

	bit stage_start_mul [0:5];
	reg [15:0] stage_a_mul [0:5];
	reg [15:0] stage_b_mul [0:5];

	bit prev_start = 1'b0;
	always @(posedge clk) begin
		prev_start <= start;
	end
	wire start_pulse = start && !prev_start;

	assign valid_bus[0] = start_pulse;
	assign x_bus[0] = x;
	assign y_bus[0] = 16'b0;
	assign stall_bus[6] = 1'b0;

	genvar i;
	generate
		for (i = 0; i < 6; i++) begin : gen_major_stages_cbrt
			localparam int CUR_S = 15 - 3 * i;

			cbrt_major_stage #(
				.S_VAL(CUR_S)
			) u_major (
				.clk(clk),
				.stall_in(stall_bus[i+1]),
				.stall_out(stall_bus[i]),
				.valid_in(valid_bus[i]),
				.x_in(x_bus[i]),
				.y_in(y_bus[i]),
				.valid_out(valid_bus[i+1]),
				.x_out(x_bus[i+1]),
				.y_out(y_bus[i+1]),
				.start_sub(stage_start_sub[i]),
				.done_sub(stage_done_sub[i]),
				.x_sub_arg(stage_x_arg[i]),
				.b_sub_arg(stage_b_arg[i]),
				.x_sub_res(x_sub_res),
				.start_mul(stage_start_mul[i]),
				.done_mul(done_mul),
				.a_mul_arg(stage_a_mul[i]),
				.b_mul_arg(stage_b_mul[i]),
				.c_mul_res(c_mul_res)
			);

			assign mtx_req[i] = stage_start_sub[i];
			assign mtx_req_a[i] = stage_x_arg[i];
			assign mtx_req_b[i] = stage_b_arg[i];
			always @* begin
				stage_done_sub[i] = mtx_stage_done[i];
			end
		end
	endgenerate

	assign mtx_req[6] = 1'b0;
	assign mtx_req_a[6] = 16'b0;
	assign mtx_req_b[6] = 16'b0;
	assign mtx_req[7] = 1'b0;
	assign mtx_req_a[7] = 16'b0;
	assign mtx_req_b[7] = 16'b0;

	sum_mutex sub_mtx (
		.clk(clk),
		.req(mtx_req),
		.req_a(mtx_req_a),
		.req_b(mtx_req_b),
		.start_sum(start_sub),
		.a_sum_arg(x_sub_arg),
		.b_sum_arg(b_sub_arg),
		.done_sum(done_sub),
		.stage_done_sum(mtx_stage_done)
	);

	always @* begin
		start_mul = 1'b0;
		a_mul_arg = 16'b0;
		b_mul_arg = 16'b0;

		for (int k = 5; k >= 0; k--) begin
			if (stage_start_mul[k] && !start_mul) begin
				start_mul = 1'b1;
				a_mul_arg = stage_a_mul[k];
				b_mul_arg = stage_b_mul[k];
			end
		end
	end

	always @* begin
		done = valid_bus[6];
		y = valid_bus[6] ? y_bus[6] : 16'b0;
	end
endmodule

module function_result_pipelined (
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a,
	input reg [15:0] b,
	output reg [15:0] c,

	output bit start_add,
	input wire done_add,
	output reg [15:0] a_add_arg,
	output reg [15:0] b_add_arg,
	input reg [15:0] c_add_res,

	output bit start_sqrt,
	input wire done_sqrt,
	output reg [15:0] x_sqrt_arg,
	input reg [15:0] y_sqrt_res,

	output bit start_cbrt,
	input wire done_cbrt,
	output reg [15:0] x_cbrt_arg,
	input reg [15:0] y_cbrt_res
);
	bit prev_start = 1'b0;
	always @(posedge clk) begin
		prev_start <= start;
	end
	wire start_pulse = start && !prev_start;

	bit cbrt_valid_q;
	reg [15:0] cbrt_reg_q;
	bit sqrt_valid_q;
	reg [15:0] sqrt_reg_q;

	bit both_ready;
	assign both_ready = cbrt_valid_q && sqrt_valid_q;

	typedef enum bit [1:0] {
		IDLE,
		ADD_WAIT,
		OUTPUT
	} add_state_t;

	add_state_t st, st_next;
	reg [15:0] a_hold, b_hold;
	reg [15:0] out_reg_q;
	bit out_valid_q;

	always @(posedge clk) begin
		st <= st_next;
	end

	always @(posedge clk) begin
		if (start_pulse) begin
			cbrt_valid_q <= 1'b0;
			sqrt_valid_q <= 1'b0;
		end else begin
			if (done_cbrt) begin
				cbrt_reg_q <= y_cbrt_res;
				cbrt_valid_q <= 1'b1;
			end
			if (done_sqrt) begin
				sqrt_reg_q <= y_sqrt_res;
				sqrt_valid_q <= 1'b1;
			end
			if (st == ADD_WAIT && done_add) begin
				cbrt_valid_q <= 1'b0;
				sqrt_valid_q <= 1'b0;
			end
		end
	end

	always @(posedge clk) begin
		if (st == IDLE && both_ready) begin
			a_hold <= cbrt_reg_q;
			b_hold <= sqrt_reg_q;
		end
		if (st == ADD_WAIT && done_add) begin
			out_reg_q <= c_add_res;
			out_valid_q <= 1'b1;
		end else if (st == OUTPUT) begin
			out_valid_q <= 1'b0;
		end
	end

	always @* begin
		st_next = st;
		start_cbrt = 1'b0;
		x_cbrt_arg = 16'b0;
		start_sqrt = 1'b0;
		x_sqrt_arg = 16'b0;
		start_add = 1'b0;
		a_add_arg = 16'b0;
		b_add_arg = 16'b0;
		done = 1'b0;
		c = 16'b0;

		if (start_pulse) begin
			start_cbrt = 1'b1;
			x_cbrt_arg = a;
			start_sqrt = 1'b1;
			x_sqrt_arg = b;
		end

		case (st)
			IDLE: begin
				if (both_ready) begin
					start_add = 1'b1;
					a_add_arg = cbrt_reg_q;
					b_add_arg = sqrt_reg_q;
					st_next = ADD_WAIT;
				end
			end

			ADD_WAIT: begin
				start_add = 1'b1;
				a_add_arg = a_hold;
				b_add_arg = b_hold;
				if (done_add) begin
					st_next = OUTPUT;
				end
			end

			OUTPUT: begin
				done = out_valid_q;
				c = out_reg_q;
				st_next = IDLE;
			end

			default: begin
				st_next = IDLE;
			end
		endcase
	end
endmodule

module multiplexer
(
	input reg [15:0] a1, b1, a2, b2, a3, b3,
	input wire start1, start2, start3,
	output reg [15:0] a, b,
	output bit start
);
	always @* begin
		a = 0;
		b = 0;
		start = 0;
		
		if (start1) begin
			a = a1;
			b = b1;
			start = start1;
		end
		if (start2) begin
			a = a2;
			b = b2;
			start = start2;
		end
		if (start3) begin
			a = a3;
			b = b3;
			start = start3;
		end
	end
endmodule

module seg_indicator
(
	input wire clk,
	input reg [15:0] result,
	output reg [7:0] seg_sel,
	output reg [7:0] seg_data
);
	typedef enum bit [3:0] {
		HIGH_DIGIT,
		MID_DIGIT,
		LOW_DIGIT
	} state_t;
	
	state_t state, state_next;
	reg [3:0] current_digit;
	reg [15:0] div_counter = 0;
	wire mux_clk;
	
	assign mux_clk = div_counter[13];
	
	always @(posedge clk) begin
		div_counter <= div_counter + 16'd1;
	end
	
	always @(posedge mux_clk) begin
		state <= state_next;
	end
	
	always @* begin
		seg_sel = 8'b11111111;
		state_next = state;
		
		case (state)
			LOW_DIGIT: begin
				seg_sel = 8'b11111110;
				current_digit = 4'(result % 16'd10);
				state_next = MID_DIGIT;
			end
			
			MID_DIGIT: begin
				seg_sel = 8'b11111101;
				current_digit = 4'((result / 16'd10) % 16'd10);
				state_next = HIGH_DIGIT;
			end
			
			HIGH_DIGIT: begin
				seg_sel = 8'b11111011;
				current_digit = 4'((result / 16'd100) % 16'd10);
				state_next = LOW_DIGIT;
			end
			
			default: begin
				state_next = LOW_DIGIT;
			end
		endcase
	end
	
	decode_digit decoder(
		.digit(current_digit),
		.seg_data(seg_data)
	);
endmodule

module decode_digit
(
	input reg [3:0] digit,
	output reg [7:0] seg_data
);
	always @* begin
		case (digit)
			4'd0: seg_data = 8'b1100_0000;
			4'd1: seg_data = 8'b1111_1001;
			4'd2: seg_data = 8'b1010_0100;
			4'd3: seg_data = 8'b1011_0000;
			4'd4: seg_data = 8'b1001_1001;
			4'd5: seg_data = 8'b1001_0010;
			4'd6: seg_data = 8'b1000_0010;
			4'd7: seg_data = 8'b1111_1000;
			4'd8: seg_data = 8'b1000_0000;
			4'd9: seg_data = 8'b1001_0000;
			default: seg_data = 8'b11111111;
		endcase
	end
endmodule