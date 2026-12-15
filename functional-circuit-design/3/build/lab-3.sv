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
	cubic_root cbrt_instance(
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
	function_result fn_instance(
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
		idx += 1;
		start = 0;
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
		idx += 1;
		start = 0;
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
	
	summator sum_instance(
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
		idx += 1;
		start = 0;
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
	
	summator sum_instance(
		.clk(clk),
		.start(start_sub),
		.done(done_sub),
		.a(a_sub), .b(b_sub),
		.c(c_sub)
	);
	
	multiplier mul_instance(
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
		idx += 1;
		reset = 1;
		start = 0;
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
	input reg clk,
	input reg valid_in,
	input reg [15:0] x_in,
	input reg [15:0] y_in,
	output reg valid_out,
	output reg [15:0] x_out,
	output reg [15:0] y_out
);
	reg [15:0] shifted_y;
	assign shifted_y = y_in >> 1;

	always @(posedge clk) begin
		valid_out <= valid_in;
		x_out <= x_in;
		y_out <= shifted_y;
	end
endmodule

module sqrt_minor_stage1 #(
	parameter reg [15:0] M_MASK = 16'h4000
) (
	input reg clk,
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
	typedef enum bit [1:0] {
		WAIT_VALID,
		SUB_WAIT
	} sub_state_t;

	sub_state_t st, st_next;
	reg [15:0] b_cand;
	reg need_sub;

	always @* begin
		b_cand = y_in | M_MASK;
		need_sub = valid_in && (x_in >= b_cand);
	end

	always @(posedge clk) begin
		st <= st_next;
	end

	always @* begin
		st_next = st;
		valid_out = 1'b0;
		x_out = x_in;
		y_out = y_in;
		start_sub = 1'b0;
		x_sub_arg = x_in;
		b_sub_arg = -b_cand;

		case (st)
			WAIT_VALID: begin
				if (valid_in) begin
					if (need_sub) begin
						start_sub = 1'b1;
						st_next = SUB_WAIT;
					end else begin
						valid_out = 1'b1;
						x_out = x_in;
						y_out = y_in;
					end
				end
			end

			SUB_WAIT: begin
				x_sub_arg = x_in;
				b_sub_arg = -b_cand;
				if (done_sub) begin
					valid_out = 1'b1;
					x_out = x_sub_res;
					y_out = y_in | M_MASK;
					st_next = WAIT_VALID;
				end
			end

			default: begin
				st_next = WAIT_VALID;
			end
		endcase
	end
endmodule

module sqrt_major_stage #(
	parameter reg [15:0] M_MASK = 16'h4000
) (
	input reg clk,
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

	sqrt_minor_stage0 u_mu0 (
		.clk(clk),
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

module sub_arbiter (
	input wire clk,
	input wire req [0:7],
	input wire [15:0] req_x [0:7],
	input wire [15:0] req_b [0:7],
	output bit start_sub,
	output reg [15:0] x_sub_arg,
	output reg [15:0] b_sub_arg,
	input wire done_sub,
	output bit stage_done_sub [0:7]
);
	typedef enum bit {
		FREE,
		BUSY
	} arb_state_t;

	arb_state_t state, state_next;
	reg [2:0] owner, owner_next;
	reg [15:0] held_x, held_x_next;
	reg [15:0] held_b, held_b_next;

	always @(posedge clk) begin
		state <= state_next;
		owner <= owner_next;
		held_x <= held_x_next;
		held_b <= held_b_next;
	end

	always @* begin
		state_next = state;
		owner_next = owner;
		held_x_next = held_x;
		held_b_next = held_b;

		start_sub = 1'b0;
		x_sub_arg = 16'b0;
		b_sub_arg = 16'b0;

		for (int k = 0; k < 8; k++) begin
			stage_done_sub[k] = 1'b0;
		end

		case (state)
			FREE: begin
				for (int k = 7; k >= 0; k--) begin
					if (req[k] && !start_sub) begin
						start_sub = 1'b1;
						x_sub_arg = req_x[k];
						b_sub_arg = req_b[k];
						owner_next = k[2:0];
						held_x_next = req_x[k];
						held_b_next = req_b[k];
						state_next = BUSY;
					end
				end
			end

			BUSY: begin
				x_sub_arg = held_x;
				b_sub_arg = held_b;
				if (done_sub) begin
					stage_done_sub[owner] = 1'b1;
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
	input reg [15:0] x_sub_res
);
	reg valid_bus [0:8];
	reg [15:0] x_bus [0:8];
	reg [15:0] y_bus [0:8];

	reg stage_start_sub [0:7];
	reg stage_done_sub [0:7];
	reg [15:0] stage_x_arg [0:7];
	reg [15:0] stage_b_arg [0:7];

	assign valid_bus[0] = start;
	assign x_bus[0] = x;
	assign y_bus[0] = 16'b0;

	genvar i;
	generate
		for (i = 0; i < 8; i++) begin : gen_major_stages_sqrt
			localparam reg [15:0] CUR_MASK = 16'h0001 << (14 - 2 * i);

			sqrt_major_stage #(
				.M_MASK(CUR_MASK)
			) u_major (
				.clk(clk),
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

	sub_arbiter u_sub_arbiter (
		.clk(clk),
		.req(stage_start_sub),
		.req_x(stage_x_arg),
		.req_b(stage_b_arg),
		.start_sub(start_sub),
		.x_sub_arg(x_sub_arg),
		.b_sub_arg(b_sub_arg),
		.done_sub(done_sub),
		.stage_done_sub(stage_done_sub)
	);

	always @* begin
		done = valid_bus[8];
		y = valid_bus[8] ? y_bus[8] : 16'b0;
	end
endmodule

module cubic_root
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] x,
	output reg [15:0] y,
	
	output bit start_sub,
	input wire done_sub,
	output reg [15:0] x_sub_arg, b_sub_arg,
	input reg [15:0] x_sub_res,
	
	output bit start_mul,
	input wire done_mul,
	output reg [15:0] a_mul_arg, b_mul_arg,
	input reg [31:0] c_mul_res
);
	typedef enum bit [3:0] {
		IDLE,
		BRANCH_S,
		SHIFT_Y,
		MUL_3_BEGIN,
		MUL_3_WAIT,
		MUL_SQ_BEGIN,
		MUL_SQ_WAIT,
		FINISH_B,
		BRANCH_X,
		SUB_BEGIN,
		SUB_WAIT,
		END_BRANCH,
		DONE
	} state_t;
	
	state_t state, state_next;
	bit [5:0] s, s_next;
	reg [15:0] x_buf, x_buf_next;
	reg [15:0] y_buf, y_buf_next;
	reg [31:0] b_buf, b_buf_next;
	bit is_sq, is_sq_next;
	
	always @(posedge clk) begin
		state <= state_next;
		x_buf <= x_buf_next;
		y_buf <= y_buf_next;
		b_buf <= b_buf_next;
		s <= s_next;
		is_sq <= is_sq_next;
	end
	
	always @* begin
		state_next = state;
		x_buf_next = x_buf;
		y_buf_next = y_buf;
		b_buf_next = b_buf;
		is_sq_next = is_sq;
		s_next = s;
		
		done = 0;
		y = 0;
		start_sub = 0;
		x_sub_arg = x_buf;
		b_sub_arg = shortint'(~b_buf + 1'b1);
		start_mul = 0;
		a_mul_arg = is_sq ? shortint'(b_buf) : 16'd3;
		b_mul_arg = is_sq ? y_buf + 1'b1 : y_buf;
		
		case (state)
			IDLE: begin
				if (start) begin
					y_buf_next = 0;
					x_buf_next = x;
					s_next = 5'd15;
					state_next = BRANCH_S;
				end
			end
			
			BRANCH_S: begin
				if (s <= 15) begin
					state_next = SHIFT_Y;
				end else begin
					state_next = DONE;
				end
			end
			
			SHIFT_Y: begin
				y_buf_next <<= 1;
				state_next = MUL_3_BEGIN;
			end
			
			MUL_3_BEGIN: begin
				is_sq_next = 0;
				start_mul = 1;
				state_next = MUL_3_WAIT;
			end
			
			MUL_3_WAIT: begin
				if (done_mul) begin
					b_buf_next = c_mul_res;
					state_next = MUL_SQ_BEGIN;
				end
			end
			
			MUL_SQ_BEGIN: begin
				is_sq_next = 1;
				start_mul = 1;
				state_next = MUL_SQ_WAIT;
			end
			
			MUL_SQ_WAIT: begin
				if (done_mul) begin
					b_buf_next = c_mul_res;
					state_next = FINISH_B;
				end
			end
			
			FINISH_B: begin
				b_buf_next = (b_buf_next + 32'b1) << s;
				state_next = BRANCH_X;
			end
			
			BRANCH_X: begin
				if (x_buf >= b_buf) begin
					state_next = SUB_BEGIN;
				end else begin
					state_next = END_BRANCH;
				end
			end
			
			SUB_BEGIN: begin
				start_sub = 1;
				state_next = SUB_WAIT;
			end
			
			SUB_WAIT: begin
				if (done_sub) begin
					x_buf_next = x_sub_res;
					y_buf_next += 1'b1;
					state_next = END_BRANCH;
				end
			end
			
			END_BRANCH: begin
				s_next -= 2'd3;
				state_next = BRANCH_S;
			end
			
			DONE: begin
				y = y_buf;
				done = 1;
				state_next = IDLE;
			end
			
			default: begin
				state_next = IDLE;
			end
		endcase
	end
endmodule

module function_result
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a, b,
	output reg [15:0] c,
	
	output bit start_add,
	input wire done_add,
	output reg [15:0] a_add_arg, b_add_arg,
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
	typedef enum bit [3:0] {
		IDLE,
		SQRT_BEGIN,
		SQRT_WAIT,
		CBRT_BEGIN,
		CBRT_WAIT,
		ADD_BEGIN,
		ADD_WAIT,
		DONE
	} state_t;
	
	state_t state, state_next;
	reg [15:0] a_buf, a_buf_next;
	reg [15:0] b_buf, b_buf_next;
	
	always @(posedge clk) begin
		state <= state_next;
		a_buf <= a_buf_next;
		b_buf <= b_buf_next;
	end
	
	always @* begin
		state_next = state;
		a_buf_next = a_buf;
		b_buf_next = b_buf;
		
		done = 0;
		c = 0;
		start_add = 0;
		a_add_arg = 0;
		b_add_arg = 0;
		start_sqrt = 0;
		x_sqrt_arg = 0;
		start_cbrt = 0;
		x_cbrt_arg = 0;
		
		case (state)
			IDLE: begin
				if (start) begin
					state_next = SQRT_BEGIN;
				end
			end
			
			SQRT_BEGIN: begin
				x_sqrt_arg = b;
				start_sqrt = 1;
				state_next = SQRT_WAIT;
			end
			
			SQRT_WAIT: begin
				if (done_sqrt) begin
					b_buf_next = y_sqrt_res;
					state_next = CBRT_BEGIN;
				end
			end
			
			CBRT_BEGIN: begin
				x_cbrt_arg = a;
				start_cbrt = 1;
				state_next = CBRT_WAIT;
			end
			
			CBRT_WAIT: begin
				if (done_cbrt) begin
					a_buf_next = y_cbrt_res;
					state_next = ADD_BEGIN;
				end
			end
			
			ADD_BEGIN: begin
				a_add_arg = a_buf;
				b_add_arg = b_buf;
				start_add = 1;
				state_next = ADD_WAIT;
			end
			
			ADD_WAIT: begin
				if (done_add) begin
					done = 1;
					c = c_add_res;
					state_next = IDLE;
				end
			end
			
			default: begin
				state_next = IDLE;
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