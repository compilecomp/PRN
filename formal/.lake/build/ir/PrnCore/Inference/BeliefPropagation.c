// Lean compiler output
// Module: PrnCore.Inference.BeliefPropagation
// Imports: public import Init public meta import Init public import PrnCore.Inference.SumProduct
#include <lean/lean.h>
#if defined(__clang__)
#pragma clang diagnostic ignored "-Wunused-parameter"
#pragma clang diagnostic ignored "-Wunused-label"
#elif defined(__GNUC__) && !defined(__CLANG__)
#pragma GCC diagnostic ignored "-Wunused-parameter"
#pragma GCC diagnostic ignored "-Wunused-label"
#pragma GCC diagnostic ignored "-Wunused-but-set-variable"
#endif
#ifdef __cplusplus
extern "C" {
#endif
lean_object* l_Rat_mul(lean_object*, lean_object*);
lean_object* lp_PrnCore_valuesN(lean_object*);
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
lean_object* l_Rat_div(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor___lam__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor___lam__0___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headWeight(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00headBelief_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg___lam__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headBelief(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___boxed(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor___lam__0(lean_object* v_weight_1_, lean_object* v_c_2_, lean_object* v_vals_3_){
_start:
{
lean_object* v___x_4_; lean_object* v___x_5_; 
v___x_4_ = lean_apply_1(v_weight_1_, v_vals_3_);
v___x_5_ = l_Rat_mul(v_c_2_, v___x_4_);
return v___x_5_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor___lam__0___boxed(lean_object* v_weight_6_, lean_object* v_c_7_, lean_object* v_vals_8_){
_start:
{
lean_object* v_res_9_; 
v_res_9_ = lp_PrnCore_scaleFactor___lam__0(v_weight_6_, v_c_7_, v_vals_8_);
lean_dec_ref(v_c_7_);
return v_res_9_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_scaleFactor(lean_object* v_c_10_, lean_object* v_f_11_){
_start:
{
lean_object* v_scope_12_; lean_object* v_weight_13_; lean_object* v___x_15_; uint8_t v_isShared_16_; uint8_t v_isSharedCheck_21_; 
v_scope_12_ = lean_ctor_get(v_f_11_, 0);
v_weight_13_ = lean_ctor_get(v_f_11_, 1);
v_isSharedCheck_21_ = !lean_is_exclusive(v_f_11_);
if (v_isSharedCheck_21_ == 0)
{
v___x_15_ = v_f_11_;
v_isShared_16_ = v_isSharedCheck_21_;
goto v_resetjp_14_;
}
else
{
lean_inc(v_weight_13_);
lean_inc(v_scope_12_);
lean_dec(v_f_11_);
v___x_15_ = lean_box(0);
v_isShared_16_ = v_isSharedCheck_21_;
goto v_resetjp_14_;
}
v_resetjp_14_:
{
lean_object* v___f_17_; lean_object* v___x_19_; 
v___f_17_ = lean_alloc_closure((void*)(lp_PrnCore_scaleFactor___lam__0___boxed), 3, 2);
lean_closure_set(v___f_17_, 0, v_weight_13_);
lean_closure_set(v___f_17_, 1, v_c_10_);
if (v_isShared_16_ == 0)
{
lean_ctor_set(v___x_15_, 1, v___f_17_);
v___x_19_ = v___x_15_;
goto v_reusejp_18_;
}
else
{
lean_object* v_reuseFailAlloc_20_; 
v_reuseFailAlloc_20_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v_reuseFailAlloc_20_, 0, v_scope_12_);
lean_ctor_set(v_reuseFailAlloc_20_, 1, v___f_17_);
v___x_19_ = v_reuseFailAlloc_20_;
goto v_reusejp_18_;
}
v_reusejp_18_:
{
return v___x_19_;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headWeight(lean_object* v_f_22_, lean_object* v_a_23_){
_start:
{
lean_object* v_weight_24_; lean_object* v___x_26_; uint8_t v_isShared_27_; uint8_t v_isSharedCheck_33_; 
v_weight_24_ = lean_ctor_get(v_f_22_, 1);
v_isSharedCheck_33_ = !lean_is_exclusive(v_f_22_);
if (v_isSharedCheck_33_ == 0)
{
lean_object* v_unused_34_; 
v_unused_34_ = lean_ctor_get(v_f_22_, 0);
lean_dec(v_unused_34_);
v___x_26_ = v_f_22_;
v_isShared_27_ = v_isSharedCheck_33_;
goto v_resetjp_25_;
}
else
{
lean_inc(v_weight_24_);
lean_dec(v_f_22_);
v___x_26_ = lean_box(0);
v_isShared_27_ = v_isSharedCheck_33_;
goto v_resetjp_25_;
}
v_resetjp_25_:
{
lean_object* v___x_28_; lean_object* v___x_30_; 
v___x_28_ = lean_box(0);
if (v_isShared_27_ == 0)
{
lean_ctor_set_tag(v___x_26_, 1);
lean_ctor_set(v___x_26_, 1, v___x_28_);
lean_ctor_set(v___x_26_, 0, v_a_23_);
v___x_30_ = v___x_26_;
goto v_reusejp_29_;
}
else
{
lean_object* v_reuseFailAlloc_32_; 
v_reuseFailAlloc_32_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_32_, 0, v_a_23_);
lean_ctor_set(v_reuseFailAlloc_32_, 1, v___x_28_);
v___x_30_ = v_reuseFailAlloc_32_;
goto v_reusejp_29_;
}
v_reusejp_29_:
{
lean_object* v___x_31_; 
v___x_31_ = lean_apply_1(v_weight_24_, v___x_30_);
return v___x_31_;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00headBelief_spec__0(lean_object* v_f_35_, lean_object* v_a_36_, lean_object* v_a_37_){
_start:
{
if (lean_obj_tag(v_a_36_) == 0)
{
lean_object* v___x_38_; 
lean_dec_ref(v_f_35_);
v___x_38_ = l_List_reverse___redArg(v_a_37_);
return v___x_38_;
}
else
{
lean_object* v_head_39_; lean_object* v_tail_40_; lean_object* v___x_42_; uint8_t v_isShared_43_; uint8_t v_isSharedCheck_49_; 
v_head_39_ = lean_ctor_get(v_a_36_, 0);
v_tail_40_ = lean_ctor_get(v_a_36_, 1);
v_isSharedCheck_49_ = !lean_is_exclusive(v_a_36_);
if (v_isSharedCheck_49_ == 0)
{
v___x_42_ = v_a_36_;
v_isShared_43_ = v_isSharedCheck_49_;
goto v_resetjp_41_;
}
else
{
lean_inc(v_tail_40_);
lean_inc(v_head_39_);
lean_dec(v_a_36_);
v___x_42_ = lean_box(0);
v_isShared_43_ = v_isSharedCheck_49_;
goto v_resetjp_41_;
}
v_resetjp_41_:
{
lean_object* v___x_44_; lean_object* v___x_46_; 
lean_inc_ref(v_f_35_);
v___x_44_ = lp_PrnCore_headWeight(v_f_35_, v_head_39_);
if (v_isShared_43_ == 0)
{
lean_ctor_set(v___x_42_, 1, v_a_37_);
lean_ctor_set(v___x_42_, 0, v___x_44_);
v___x_46_ = v___x_42_;
goto v_reusejp_45_;
}
else
{
lean_object* v_reuseFailAlloc_48_; 
v_reuseFailAlloc_48_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_48_, 0, v___x_44_);
lean_ctor_set(v_reuseFailAlloc_48_, 1, v_a_37_);
v___x_46_ = v_reuseFailAlloc_48_;
goto v_reusejp_45_;
}
v_reusejp_45_:
{
v_a_36_ = v_tail_40_;
v_a_37_ = v___x_46_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg___lam__0(lean_object* v_f_50_, lean_object* v___x_51_, lean_object* v_a_52_){
_start:
{
lean_object* v___x_53_; lean_object* v___x_54_; lean_object* v___x_55_; lean_object* v___x_56_; lean_object* v___x_57_; 
lean_inc_ref(v_f_50_);
v___x_53_ = lp_PrnCore_headWeight(v_f_50_, v_a_52_);
v___x_54_ = lean_box(0);
v___x_55_ = lp_PrnCore_List_mapTR_loop___at___00headBelief_spec__0(v_f_50_, v___x_51_, v___x_54_);
v___x_56_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_55_);
v___x_57_ = l_Rat_div(v___x_53_, v___x_56_);
lean_dec_ref(v___x_53_);
return v___x_57_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg(lean_object* v_d_58_, lean_object* v_f_59_){
_start:
{
lean_object* v___x_60_; lean_object* v___f_61_; lean_object* v___x_62_; 
v___x_60_ = lp_PrnCore_valuesN(v_d_58_);
lean_inc(v___x_60_);
v___f_61_ = lean_alloc_closure((void*)(lp_PrnCore_headBelief___redArg___lam__0), 3, 2);
lean_closure_set(v___f_61_, 0, v_f_59_);
lean_closure_set(v___f_61_, 1, v___x_60_);
v___x_62_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_62_, 0, v___x_60_);
lean_ctor_set(v___x_62_, 1, v___f_61_);
return v___x_62_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___redArg___boxed(lean_object* v_d_63_, lean_object* v_f_64_){
_start:
{
lean_object* v_res_65_; 
v_res_65_ = lp_PrnCore_headBelief___redArg(v_d_63_, v_f_64_);
lean_dec(v_d_63_);
return v_res_65_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headBelief(lean_object* v_d_66_, lean_object* v_f_67_, lean_object* v_hnn_68_, lean_object* v_hpos_69_){
_start:
{
lean_object* v___x_70_; 
v___x_70_ = lp_PrnCore_headBelief___redArg(v_d_66_, v_f_67_);
return v___x_70_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_headBelief___boxed(lean_object* v_d_71_, lean_object* v_f_72_, lean_object* v_hnn_73_, lean_object* v_hpos_74_){
_start:
{
lean_object* v_res_75_; 
v_res_75_ = lp_PrnCore_headBelief(v_d_71_, v_f_72_, v_hnn_73_, v_hpos_74_);
lean_dec(v_d_71_);
return v_res_75_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Inference_SumProduct(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Inference_BeliefPropagation(uint8_t builtin) {
lean_object * res;
if (_G_initialized) return lean_io_result_mk_ok(lean_box(0));
_G_initialized = true;
lean_initialize_runtime_module();
res = initialize_Init(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_Init(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Inference_SumProduct(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
