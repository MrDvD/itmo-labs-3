`timescale 1ns / 1ps

module main
(
	input wire clk,
	input wire start, reset,
	input reg[15:0] a, b,
	input reg[4:0] test_num,
	output reg[16:0] c,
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
	
	always @(posedge clk or posedge reset) begin
		 if (reset) begin
			  done_buf <= 1'b0;
			  result_buf <= 17'd0;
		 end else if (done_buf_next) begin
			  done_buf <= 1'b1;
			  result_buf <= c;
		 end
	end

	always @(posedge clk or posedge reset) begin
		if (reset) begin
			start_buf  <= 1'b0;
		end else begin
			start_buf  <= start_buf_next;
		end
	end
	
	assign done = done_buf;
	assign start_status = start_buf;
	
	always @* begin
		start_buf_next = start_buf;
		if (start) begin
			start_buf_next = 1;
		end
		if (reset) begin
			start_buf_next = 0;
		end
	end
	
	summator sum_instance(
		.clk(clk),
		.start(sum_start),
		.done(sum_done),
		.a(sum_a), .b(sum_b),
		.c(sum_c)
	);
	multiplier mul_instance(
		.clk(clk),
		.start(mul_start),
		.done(mul_done),
		.a(mul_a), .b(mul_b),
		.c(mul_c)
	);
	
	square_root sqrt_instance(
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
		.a(a), .b(b),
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
		.test_num(test_num),
		.seg_sel(seg_sel),
		.seg_data(seg_data)
	);
endmodule

module main_hardcode
(
	input wire clk,
	input wire RESET,
	input wire KEY1,
	input wire KEY2,
	input wire [15:0] a,
	input wire [15:0] b,
	output wire [16:0] c,
	output wire [16:0] fictious_c,
	output wire LED2,
	output wire LED3,
	output wire [7:0] seg_sel,
	output wire [7:0] seg_data
);
	reg [15:0] test_data [0:2][0:9] = '{
		'{16'd8, 16'd512, 16'd0, 16'd65535, 16'd65535, 16'd27, 16'd1, 16'd1000, 16'd2, 16'd65535},
		'{16'd4, 16'd49,  16'd1, 16'd65535, 16'd0,     16'd16, 16'd0, 16'd10000, 16'd2, 16'd1},
		'{16'd4, 16'd15,  16'd1, 16'd295,   16'd40,    16'd7,  16'd1, 16'd110,  16'd2, 16'd41}
	};

	reg [3:0] idx = 4'd0;
	reg key2_prev = 1'b1;

	assign fictious_c = a + b;

	always @(posedge clk) begin
		key2_prev <= KEY2;

		if (~RESET) begin
			idx <= 4'd0;
		end else if (key2_prev && !KEY2) begin
			idx <= (idx == 4'd9) ? 4'd0 : (idx + 4'd1);
		end
	end

	main dut
	(
		.clk(clk),
		.start(~KEY1),
		.reset(~RESET),
		.a(test_data[0][idx]),
		.b(test_data[1][idx]),
		.test_num(idx),
		.c(c),
		.done(LED3),
		.start_status(LED2),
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
		idx += 1;
		start = 0;
	end

	summator sum_instance(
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
	
	multiplier mul_instance(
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

	square_root sqrt_instance(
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
	
	cubic_root cbrt_instance(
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
		.clk(clk), .start(start), .reset(reset), .done(done),
		.a(a), .b(b), .c(c)
	);
endmodule

module summator
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a, b,
	output reg [15:0] c
);
	typedef enum bit [1:0] {
		IDLE,
		SUMMING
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
		
		done = 0;
		c = 0;
		a_buf_next = a_buf;
		b_buf_next = b_buf;
		
		case (state)
			IDLE: begin
				if (start) begin
					a_buf_next = a;
					b_buf_next = b;
					state_next = SUMMING;
				end
			end
			
			SUMMING: begin
				c = a_buf + b_buf;
				done = 1;
				state_next = IDLE;
			end
			
			default: begin
				state_next = IDLE;
			end
		endcase
	end
endmodule

module multiplier
(
	input wire clk,
	input wire start,
	output bit done,
	input reg [15:0] a, b,
	output reg [31:0] c
);
	typedef enum bit [2:0] {
		IDLE,
		INIT_VARS,
		BRANCH_CTR,
		BRANCH_SUM,
		DO_SUM,
		INC_CTR,
		WRITE_RES
	} state_t;
	
	state_t state, state_next;
	reg [31:0] part_res, part_res_next;
	reg [4:0] ctr, ctr_next;
	
	always @(posedge clk) begin
		state <= state_next;
		ctr <= ctr_next;
		part_res <= part_res_next;
	end
	
	always @* begin
		state_next = state;
		ctr_next = ctr;
		part_res_next = part_res;
		
		done = 0;
		c = 0;
		
		case (state)
			IDLE: begin
				if (start) begin
					state_next = INIT_VARS;
				end
			end
			
			INIT_VARS: begin
				ctr_next = 0;
				part_res_next = 0;
				state_next = BRANCH_CTR;
			end
			
			BRANCH_CTR: begin
				if (ctr < 16) begin
					state_next = BRANCH_SUM;
				end else begin
					state_next = WRITE_RES;
				end
			end
			
			BRANCH_SUM: begin
				if (b[ctr] == 1'b1) begin
					state_next = DO_SUM;
				end else begin
					state_next = INC_CTR;
				end
			end
			
			DO_SUM: begin
				part_res_next += a << ctr;
				state_next = INC_CTR;
			end
			
			INC_CTR: begin
				ctr_next += 1'b1;
				state_next = BRANCH_CTR;
			end
			
			WRITE_RES: begin
				done = 1;
				c = part_res;
				state_next = IDLE;
			end
			
			default: begin
				state_next = IDLE;
			end
		endcase
	end
endmodule

module square_root
(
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
	typedef enum bit [2:0] {
		IDLE,
		BRANCH_M,
		EXTRACT,
		BRANCH_X,
		SUB_BEGIN,
		SUB_WAIT,
		END_BRANCH,
		DONE
	} state_t;
	
	state_t state, state_next;
	reg [15:0] x_buf, x_buf_next;
	reg [15:0] y_buf, y_buf_next;
	reg [15:0] m, m_next;
	reg [15:0] b, b_neg;
	
	always @(posedge clk) begin
		state <= state_next;
		x_buf <= x_buf_next;
		y_buf <= y_buf_next;
		m <= m_next;
	end
	
	assign b = (y_buf << 1) | m;
	
	always @* begin
		state_next = state;
		x_buf_next = x_buf;
		y_buf_next = y_buf;
		m_next = m;
		
		done = 0;
		y = 0;
		start_sub = 0;
		x_sub_arg = x_buf;
		b_sub_arg = -b;
		
		case (state)
			IDLE: begin
				if (start) begin
					m_next = 16'b1 << 14;
					y_buf_next = 0;
					x_buf_next = x;
					state_next = BRANCH_M;
				end
			end
			
			BRANCH_M: begin
				if (m != 0) begin
					state_next = EXTRACT;
				end else begin
					state_next = DONE;
				end
			end
			
			EXTRACT: begin
				y_buf_next >>= 1;
				state_next = BRANCH_X;
			end
			
			BRANCH_X: begin
				if (x_buf >= b) begin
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
					y_buf_next |= m;
					state_next = END_BRANCH;
				end
			end
			
			END_BRANCH: begin
				m_next >>= 2;
				state_next = BRANCH_M;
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
	input reg [4:0] test_num,
	input reg [15:0] result,
	output reg [7:0] seg_sel,
	output reg [7:0] seg_data
);
	typedef enum bit [3:0] {
		HIGH_DIGIT,
		MID_DIGIT,
		LOW_DIGIT,
		TEST_NUM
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
				state_next = TEST_NUM;
			end
			
			TEST_NUM: begin
				seg_sel = 8'b01111111;
				current_digit = test_num;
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