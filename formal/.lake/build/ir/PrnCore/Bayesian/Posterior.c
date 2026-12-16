// Lean compiler output
// Module: PrnCore.Bayesian.Posterior
// Imports: public import Init public meta import Init public import PrnCore.Bayesian.Prior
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
lean_object* l_Rat_div(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorMass(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00evidenceMass_spec__0(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_evidenceMass(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid___redArg___lam__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00posteriorPredictive_spec__0(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive___redArg___lam__0(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_posteriorMass(lean_object* v_m_1_, lean_object* v_y_2_, lean_object* v_00_u03b8_3_){
_start:
{
lean_object* v_prior_4_; lean_object* v_likelihood_5_; lean_object* v_mass_6_; lean_object* v___x_7_; lean_object* v___x_8_; lean_object* v___x_9_; 
v_prior_4_ = lean_ctor_get(v_m_1_, 0);
lean_inc_ref(v_prior_4_);
v_likelihood_5_ = lean_ctor_get(v_m_1_, 2);
lean_inc_ref(v_likelihood_5_);
lean_dec_ref(v_m_1_);
v_mass_6_ = lean_ctor_get(v_prior_4_, 1);
lean_inc_ref(v_mass_6_);
lean_dec_ref(v_prior_4_);
lean_inc(v_00_u03b8_3_);
v___x_7_ = lean_apply_2(v_likelihood_5_, v_y_2_, v_00_u03b8_3_);
v___x_8_ = lean_apply_1(v_mass_6_, v_00_u03b8_3_);
v___x_9_ = l_Rat_mul(v___x_7_, v___x_8_);
lean_dec_ref(v___x_7_);
return v___x_9_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00evidenceMass_spec__0(lean_object* v_m_10_, lean_object* v_y_11_, lean_object* v_a_12_, lean_object* v_a_13_){
_start:
{
if (lean_obj_tag(v_a_12_) == 0)
{
lean_object* v___x_14_; 
lean_dec(v_y_11_);
lean_dec_ref(v_m_10_);
v___x_14_ = l_List_reverse___redArg(v_a_13_);
return v___x_14_;
}
else
{
lean_object* v_head_15_; lean_object* v_tail_16_; lean_object* v___x_18_; uint8_t v_isShared_19_; uint8_t v_isSharedCheck_25_; 
v_head_15_ = lean_ctor_get(v_a_12_, 0);
v_tail_16_ = lean_ctor_get(v_a_12_, 1);
v_isSharedCheck_25_ = !lean_is_exclusive(v_a_12_);
if (v_isSharedCheck_25_ == 0)
{
v___x_18_ = v_a_12_;
v_isShared_19_ = v_isSharedCheck_25_;
goto v_resetjp_17_;
}
else
{
lean_inc(v_tail_16_);
lean_inc(v_head_15_);
lean_dec(v_a_12_);
v___x_18_ = lean_box(0);
v_isShared_19_ = v_isSharedCheck_25_;
goto v_resetjp_17_;
}
v_resetjp_17_:
{
lean_object* v___x_20_; lean_object* v___x_22_; 
lean_inc(v_y_11_);
lean_inc_ref(v_m_10_);
v___x_20_ = lp_PrnCore_posteriorMass(v_m_10_, v_y_11_, v_head_15_);
if (v_isShared_19_ == 0)
{
lean_ctor_set(v___x_18_, 1, v_a_13_);
lean_ctor_set(v___x_18_, 0, v___x_20_);
v___x_22_ = v___x_18_;
goto v_reusejp_21_;
}
else
{
lean_object* v_reuseFailAlloc_24_; 
v_reuseFailAlloc_24_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_24_, 0, v___x_20_);
lean_ctor_set(v_reuseFailAlloc_24_, 1, v_a_13_);
v___x_22_ = v_reuseFailAlloc_24_;
goto v_reusejp_21_;
}
v_reusejp_21_:
{
v_a_12_ = v_tail_16_;
v_a_13_ = v___x_22_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_evidenceMass(lean_object* v_m_26_, lean_object* v_y_27_){
_start:
{
lean_object* v_prior_28_; lean_object* v_domain_29_; lean_object* v___x_30_; lean_object* v___x_31_; lean_object* v___x_32_; 
v_prior_28_ = lean_ctor_get(v_m_26_, 0);
v_domain_29_ = lean_ctor_get(v_prior_28_, 0);
lean_inc(v_domain_29_);
v___x_30_ = lean_box(0);
v___x_31_ = lp_PrnCore_List_mapTR_loop___at___00evidenceMass_spec__0(v_m_26_, v_y_27_, v_domain_29_, v___x_30_);
v___x_32_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_31_);
return v___x_32_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid___redArg___lam__0(lean_object* v_m_33_, lean_object* v_y_34_, lean_object* v_00_u03b8_35_){
_start:
{
lean_object* v___x_36_; lean_object* v___x_37_; lean_object* v___x_38_; 
lean_inc(v_y_34_);
lean_inc_ref(v_m_33_);
v___x_36_ = lp_PrnCore_posteriorMass(v_m_33_, v_y_34_, v_00_u03b8_35_);
v___x_37_ = lp_PrnCore_evidenceMass(v_m_33_, v_y_34_);
v___x_38_ = l_Rat_div(v___x_36_, v___x_37_);
lean_dec_ref(v___x_36_);
return v___x_38_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid___redArg(lean_object* v_m_39_, lean_object* v_y_40_){
_start:
{
lean_object* v_prior_41_; lean_object* v_domain_42_; lean_object* v___x_44_; uint8_t v_isShared_45_; uint8_t v_isSharedCheck_50_; 
v_prior_41_ = lean_ctor_get(v_m_39_, 0);
lean_inc_ref(v_prior_41_);
v_domain_42_ = lean_ctor_get(v_prior_41_, 0);
v_isSharedCheck_50_ = !lean_is_exclusive(v_prior_41_);
if (v_isSharedCheck_50_ == 0)
{
lean_object* v_unused_51_; 
v_unused_51_ = lean_ctor_get(v_prior_41_, 1);
lean_dec(v_unused_51_);
v___x_44_ = v_prior_41_;
v_isShared_45_ = v_isSharedCheck_50_;
goto v_resetjp_43_;
}
else
{
lean_inc(v_domain_42_);
lean_dec(v_prior_41_);
v___x_44_ = lean_box(0);
v_isShared_45_ = v_isSharedCheck_50_;
goto v_resetjp_43_;
}
v_resetjp_43_:
{
lean_object* v___f_46_; lean_object* v___x_48_; 
v___f_46_ = lean_alloc_closure((void*)(lp_PrnCore_posteriorValid___redArg___lam__0), 3, 2);
lean_closure_set(v___f_46_, 0, v_m_39_);
lean_closure_set(v___f_46_, 1, v_y_40_);
if (v_isShared_45_ == 0)
{
lean_ctor_set(v___x_44_, 1, v___f_46_);
v___x_48_ = v___x_44_;
goto v_reusejp_47_;
}
else
{
lean_object* v_reuseFailAlloc_49_; 
v_reuseFailAlloc_49_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v_reuseFailAlloc_49_, 0, v_domain_42_);
lean_ctor_set(v_reuseFailAlloc_49_, 1, v___f_46_);
v___x_48_ = v_reuseFailAlloc_49_;
goto v_reusejp_47_;
}
v_reusejp_47_:
{
return v___x_48_;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorValid(lean_object* v_m_52_, lean_object* v_y_53_, lean_object* v_hpos_54_){
_start:
{
lean_object* v___x_55_; 
v___x_55_ = lp_PrnCore_posteriorValid___redArg(v_m_52_, v_y_53_);
return v___x_55_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00posteriorPredictive_spec__0(lean_object* v_m_56_, lean_object* v_y_x27_57_, lean_object* v_y_58_, lean_object* v_a_59_, lean_object* v_a_60_){
_start:
{
if (lean_obj_tag(v_a_59_) == 0)
{
lean_object* v___x_61_; 
lean_dec(v_y_58_);
lean_dec(v_y_x27_57_);
lean_dec_ref(v_m_56_);
v___x_61_ = l_List_reverse___redArg(v_a_60_);
return v___x_61_;
}
else
{
lean_object* v_head_62_; lean_object* v_tail_63_; lean_object* v___x_65_; uint8_t v_isShared_66_; uint8_t v_isSharedCheck_77_; 
v_head_62_ = lean_ctor_get(v_a_59_, 0);
v_tail_63_ = lean_ctor_get(v_a_59_, 1);
v_isSharedCheck_77_ = !lean_is_exclusive(v_a_59_);
if (v_isSharedCheck_77_ == 0)
{
v___x_65_ = v_a_59_;
v_isShared_66_ = v_isSharedCheck_77_;
goto v_resetjp_64_;
}
else
{
lean_inc(v_tail_63_);
lean_inc(v_head_62_);
lean_dec(v_a_59_);
v___x_65_ = lean_box(0);
v_isShared_66_ = v_isSharedCheck_77_;
goto v_resetjp_64_;
}
v_resetjp_64_:
{
lean_object* v_likelihood_67_; lean_object* v___x_68_; lean_object* v___x_69_; lean_object* v___x_70_; lean_object* v___x_71_; lean_object* v___x_72_; lean_object* v___x_74_; 
v_likelihood_67_ = lean_ctor_get(v_m_56_, 2);
lean_inc_ref(v_likelihood_67_);
lean_inc(v_head_62_);
lean_inc(v_y_x27_57_);
v___x_68_ = lean_apply_2(v_likelihood_67_, v_y_x27_57_, v_head_62_);
lean_inc_n(v_y_58_, 2);
lean_inc_ref_n(v_m_56_, 2);
v___x_69_ = lp_PrnCore_posteriorMass(v_m_56_, v_y_58_, v_head_62_);
v___x_70_ = lp_PrnCore_evidenceMass(v_m_56_, v_y_58_);
v___x_71_ = l_Rat_div(v___x_69_, v___x_70_);
lean_dec_ref(v___x_69_);
v___x_72_ = l_Rat_mul(v___x_68_, v___x_71_);
lean_dec_ref(v___x_68_);
if (v_isShared_66_ == 0)
{
lean_ctor_set(v___x_65_, 1, v_a_60_);
lean_ctor_set(v___x_65_, 0, v___x_72_);
v___x_74_ = v___x_65_;
goto v_reusejp_73_;
}
else
{
lean_object* v_reuseFailAlloc_76_; 
v_reuseFailAlloc_76_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_76_, 0, v___x_72_);
lean_ctor_set(v_reuseFailAlloc_76_, 1, v_a_60_);
v___x_74_ = v_reuseFailAlloc_76_;
goto v_reusejp_73_;
}
v_reusejp_73_:
{
v_a_59_ = v_tail_63_;
v_a_60_ = v___x_74_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive___redArg___lam__0(lean_object* v_prior_78_, lean_object* v_m_79_, lean_object* v_y_80_, lean_object* v_y_x27_81_){
_start:
{
lean_object* v_domain_82_; lean_object* v___x_83_; lean_object* v___x_84_; lean_object* v___x_85_; 
v_domain_82_ = lean_ctor_get(v_prior_78_, 0);
lean_inc(v_domain_82_);
lean_dec_ref(v_prior_78_);
v___x_83_ = lean_box(0);
v___x_84_ = lp_PrnCore_List_mapTR_loop___at___00posteriorPredictive_spec__0(v_m_79_, v_y_x27_81_, v_y_80_, v_domain_82_, v___x_83_);
v___x_85_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_84_);
return v___x_85_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive___redArg(lean_object* v_m_86_, lean_object* v_y_87_){
_start:
{
lean_object* v_prior_88_; lean_object* v_yDomain_89_; lean_object* v___f_90_; lean_object* v___x_91_; 
v_prior_88_ = lean_ctor_get(v_m_86_, 0);
lean_inc_ref(v_prior_88_);
v_yDomain_89_ = lean_ctor_get(v_m_86_, 1);
lean_inc(v_yDomain_89_);
v___f_90_ = lean_alloc_closure((void*)(lp_PrnCore_posteriorPredictive___redArg___lam__0), 4, 3);
lean_closure_set(v___f_90_, 0, v_prior_88_);
lean_closure_set(v___f_90_, 1, v_m_86_);
lean_closure_set(v___f_90_, 2, v_y_87_);
v___x_91_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_91_, 0, v_yDomain_89_);
lean_ctor_set(v___x_91_, 1, v___f_90_);
return v___x_91_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_posteriorPredictive(lean_object* v_m_92_, lean_object* v_y_93_, lean_object* v_hpos_94_){
_start:
{
lean_object* v___x_95_; 
v___x_95_ = lp_PrnCore_posteriorPredictive___redArg(v_m_92_, v_y_93_);
return v___x_95_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Bayesian_Prior(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Bayesian_Posterior(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Bayesian_Prior(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
