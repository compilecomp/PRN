// Lean compiler output
// Module: PrnCore.Bayesian.Prior
// Imports: public import Init public meta import Init public import PrnCore.Basic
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
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* l_Rat_mul(lean_object*, lean_object*);
lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00priorPredictive_spec__0(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_priorPredictive(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00priorPredictive_spec__0(lean_object* v_m_1_, lean_object* v_y_2_, lean_object* v_a_3_, lean_object* v_a_4_){
_start:
{
if (lean_obj_tag(v_a_3_) == 0)
{
lean_object* v___x_5_; 
lean_dec(v_y_2_);
lean_dec_ref(v_m_1_);
v___x_5_ = l_List_reverse___redArg(v_a_4_);
return v___x_5_;
}
else
{
lean_object* v_prior_6_; lean_object* v_head_7_; lean_object* v_tail_8_; lean_object* v___x_10_; uint8_t v_isShared_11_; uint8_t v_isSharedCheck_21_; 
v_prior_6_ = lean_ctor_get(v_m_1_, 0);
v_head_7_ = lean_ctor_get(v_a_3_, 0);
v_tail_8_ = lean_ctor_get(v_a_3_, 1);
v_isSharedCheck_21_ = !lean_is_exclusive(v_a_3_);
if (v_isSharedCheck_21_ == 0)
{
v___x_10_ = v_a_3_;
v_isShared_11_ = v_isSharedCheck_21_;
goto v_resetjp_9_;
}
else
{
lean_inc(v_tail_8_);
lean_inc(v_head_7_);
lean_dec(v_a_3_);
v___x_10_ = lean_box(0);
v_isShared_11_ = v_isSharedCheck_21_;
goto v_resetjp_9_;
}
v_resetjp_9_:
{
lean_object* v_likelihood_12_; lean_object* v_mass_13_; lean_object* v___x_14_; lean_object* v___x_15_; lean_object* v___x_16_; lean_object* v___x_18_; 
v_likelihood_12_ = lean_ctor_get(v_m_1_, 2);
v_mass_13_ = lean_ctor_get(v_prior_6_, 1);
lean_inc_ref(v_likelihood_12_);
lean_inc(v_head_7_);
lean_inc(v_y_2_);
v___x_14_ = lean_apply_2(v_likelihood_12_, v_y_2_, v_head_7_);
lean_inc_ref(v_mass_13_);
v___x_15_ = lean_apply_1(v_mass_13_, v_head_7_);
v___x_16_ = l_Rat_mul(v___x_14_, v___x_15_);
lean_dec_ref(v___x_14_);
if (v_isShared_11_ == 0)
{
lean_ctor_set(v___x_10_, 1, v_a_4_);
lean_ctor_set(v___x_10_, 0, v___x_16_);
v___x_18_ = v___x_10_;
goto v_reusejp_17_;
}
else
{
lean_object* v_reuseFailAlloc_20_; 
v_reuseFailAlloc_20_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_20_, 0, v___x_16_);
lean_ctor_set(v_reuseFailAlloc_20_, 1, v_a_4_);
v___x_18_ = v_reuseFailAlloc_20_;
goto v_reusejp_17_;
}
v_reusejp_17_:
{
v_a_3_ = v_tail_8_;
v_a_4_ = v___x_18_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_priorPredictive(lean_object* v_m_22_, lean_object* v_y_23_){
_start:
{
lean_object* v_prior_24_; lean_object* v_domain_25_; lean_object* v___x_26_; lean_object* v___x_27_; lean_object* v___x_28_; 
v_prior_24_ = lean_ctor_get(v_m_22_, 0);
v_domain_25_ = lean_ctor_get(v_prior_24_, 0);
lean_inc(v_domain_25_);
v___x_26_ = lean_box(0);
v___x_27_ = lp_PrnCore_List_mapTR_loop___at___00priorPredictive_spec__0(v_m_22_, v_y_23_, v_domain_25_, v___x_26_);
v___x_28_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_27_);
return v___x_28_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Bayesian_Prior(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Basic(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
