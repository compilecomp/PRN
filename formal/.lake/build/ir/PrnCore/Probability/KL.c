// Lean compiler output
// Module: PrnCore.Probability.KL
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
LEAN_EXPORT lean_object* lp_PrnCore_logSum(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00kl_spec__0___redArg(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_kl___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_kl(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00kl_spec__0(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0___redArg(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_elbo___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_elbo(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_logSum(lean_object* v_S_1_, lean_object* v_x_2_){
_start:
{
if (lean_obj_tag(v_x_2_) == 0)
{
lean_object* v_zero_3_; 
v_zero_3_ = lean_ctor_get(v_S_1_, 2);
lean_inc(v_zero_3_);
lean_dec_ref(v_S_1_);
return v_zero_3_;
}
else
{
lean_object* v_head_4_; lean_object* v_tail_5_; lean_object* v_add_6_; lean_object* v___x_7_; lean_object* v___x_8_; 
v_head_4_ = lean_ctor_get(v_x_2_, 0);
lean_inc(v_head_4_);
v_tail_5_ = lean_ctor_get(v_x_2_, 1);
lean_inc(v_tail_5_);
lean_dec_ref_known(v_x_2_, 2);
v_add_6_ = lean_ctor_get(v_S_1_, 0);
lean_inc(v_add_6_);
v___x_7_ = lp_PrnCore_logSum(v_S_1_, v_tail_5_);
v___x_8_ = lean_apply_2(v_add_6_, v_head_4_, v___x_7_);
return v___x_8_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00kl_spec__0___redArg(lean_object* v_S_9_, lean_object* v_d_10_, lean_object* v_e_11_, lean_object* v_a_12_, lean_object* v_a_13_){
_start:
{
if (lean_obj_tag(v_a_12_) == 0)
{
lean_object* v___x_14_; 
lean_dec_ref(v_e_11_);
lean_dec_ref(v_d_10_);
lean_dec_ref(v_S_9_);
v___x_14_ = l_List_reverse___redArg(v_a_13_);
return v___x_14_;
}
else
{
lean_object* v_head_15_; lean_object* v_tail_16_; lean_object* v___x_18_; uint8_t v_isShared_19_; uint8_t v_isSharedCheck_37_; 
v_head_15_ = lean_ctor_get(v_a_12_, 0);
v_tail_16_ = lean_ctor_get(v_a_12_, 1);
v_isSharedCheck_37_ = !lean_is_exclusive(v_a_12_);
if (v_isSharedCheck_37_ == 0)
{
v___x_18_ = v_a_12_;
v_isShared_19_ = v_isSharedCheck_37_;
goto v_resetjp_17_;
}
else
{
lean_inc(v_tail_16_);
lean_inc(v_head_15_);
lean_dec(v_a_12_);
v___x_18_ = lean_box(0);
v_isShared_19_ = v_isSharedCheck_37_;
goto v_resetjp_17_;
}
v_resetjp_17_:
{
lean_object* v_add_20_; lean_object* v_neg_21_; lean_object* v_smul_22_; lean_object* v_lg_23_; lean_object* v_mass_24_; lean_object* v_mass_25_; lean_object* v___x_26_; lean_object* v___x_27_; lean_object* v___x_28_; lean_object* v___x_29_; lean_object* v___x_30_; lean_object* v___x_31_; lean_object* v___x_32_; lean_object* v___x_34_; 
v_add_20_ = lean_ctor_get(v_S_9_, 0);
v_neg_21_ = lean_ctor_get(v_S_9_, 1);
v_smul_22_ = lean_ctor_get(v_S_9_, 4);
v_lg_23_ = lean_ctor_get(v_S_9_, 5);
v_mass_24_ = lean_ctor_get(v_d_10_, 1);
v_mass_25_ = lean_ctor_get(v_e_11_, 1);
lean_inc_ref(v_mass_24_);
lean_inc(v_head_15_);
v___x_26_ = lean_apply_1(v_mass_24_, v_head_15_);
lean_inc_n(v_lg_23_, 2);
lean_inc_ref(v___x_26_);
v___x_27_ = lean_apply_1(v_lg_23_, v___x_26_);
lean_inc_ref(v_mass_25_);
v___x_28_ = lean_apply_1(v_mass_25_, v_head_15_);
v___x_29_ = lean_apply_1(v_lg_23_, v___x_28_);
lean_inc(v_neg_21_);
v___x_30_ = lean_apply_1(v_neg_21_, v___x_29_);
lean_inc(v_add_20_);
v___x_31_ = lean_apply_2(v_add_20_, v___x_27_, v___x_30_);
lean_inc(v_smul_22_);
v___x_32_ = lean_apply_2(v_smul_22_, v___x_26_, v___x_31_);
if (v_isShared_19_ == 0)
{
lean_ctor_set(v___x_18_, 1, v_a_13_);
lean_ctor_set(v___x_18_, 0, v___x_32_);
v___x_34_ = v___x_18_;
goto v_reusejp_33_;
}
else
{
lean_object* v_reuseFailAlloc_36_; 
v_reuseFailAlloc_36_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_36_, 0, v___x_32_);
lean_ctor_set(v_reuseFailAlloc_36_, 1, v_a_13_);
v___x_34_ = v_reuseFailAlloc_36_;
goto v_reusejp_33_;
}
v_reusejp_33_:
{
v_a_12_ = v_tail_16_;
v_a_13_ = v___x_34_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_kl___redArg(lean_object* v_S_38_, lean_object* v_d_39_, lean_object* v_e_40_){
_start:
{
lean_object* v_domain_41_; lean_object* v___x_42_; lean_object* v___x_43_; lean_object* v___x_44_; 
v_domain_41_ = lean_ctor_get(v_d_39_, 0);
lean_inc(v_domain_41_);
v___x_42_ = lean_box(0);
lean_inc_ref(v_S_38_);
v___x_43_ = lp_PrnCore_List_mapTR_loop___at___00kl_spec__0___redArg(v_S_38_, v_d_39_, v_e_40_, v_domain_41_, v___x_42_);
v___x_44_ = lp_PrnCore_logSum(v_S_38_, v___x_43_);
return v___x_44_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_kl(lean_object* v_S_45_, lean_object* v_00_u03b1_46_, lean_object* v_d_47_, lean_object* v_e_48_){
_start:
{
lean_object* v___x_49_; 
v___x_49_ = lp_PrnCore_kl___redArg(v_S_45_, v_d_47_, v_e_48_);
return v___x_49_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00kl_spec__0(lean_object* v_00_u03b1_50_, lean_object* v_S_51_, lean_object* v_d_52_, lean_object* v_e_53_, lean_object* v_a_54_, lean_object* v_a_55_){
_start:
{
lean_object* v___x_56_; 
v___x_56_ = lp_PrnCore_List_mapTR_loop___at___00kl_spec__0___redArg(v_S_51_, v_d_52_, v_e_53_, v_a_54_, v_a_55_);
return v___x_56_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0___redArg(lean_object* v_S_57_, lean_object* v_q_58_, lean_object* v_psi_59_, lean_object* v_a_60_, lean_object* v_a_61_){
_start:
{
if (lean_obj_tag(v_a_60_) == 0)
{
lean_object* v___x_62_; 
lean_dec_ref(v_psi_59_);
lean_dec_ref(v_q_58_);
lean_dec_ref(v_S_57_);
v___x_62_ = l_List_reverse___redArg(v_a_61_);
return v___x_62_;
}
else
{
lean_object* v_head_63_; lean_object* v_tail_64_; lean_object* v___x_66_; uint8_t v_isShared_67_; uint8_t v_isSharedCheck_84_; 
v_head_63_ = lean_ctor_get(v_a_60_, 0);
v_tail_64_ = lean_ctor_get(v_a_60_, 1);
v_isSharedCheck_84_ = !lean_is_exclusive(v_a_60_);
if (v_isSharedCheck_84_ == 0)
{
v___x_66_ = v_a_60_;
v_isShared_67_ = v_isSharedCheck_84_;
goto v_resetjp_65_;
}
else
{
lean_inc(v_tail_64_);
lean_inc(v_head_63_);
lean_dec(v_a_60_);
v___x_66_ = lean_box(0);
v_isShared_67_ = v_isSharedCheck_84_;
goto v_resetjp_65_;
}
v_resetjp_65_:
{
lean_object* v_add_68_; lean_object* v_neg_69_; lean_object* v_smul_70_; lean_object* v_lg_71_; lean_object* v_mass_72_; lean_object* v___x_73_; lean_object* v___x_74_; lean_object* v___x_75_; lean_object* v___x_76_; lean_object* v___x_77_; lean_object* v___x_78_; lean_object* v___x_79_; lean_object* v___x_81_; 
v_add_68_ = lean_ctor_get(v_S_57_, 0);
v_neg_69_ = lean_ctor_get(v_S_57_, 1);
v_smul_70_ = lean_ctor_get(v_S_57_, 4);
v_lg_71_ = lean_ctor_get(v_S_57_, 5);
v_mass_72_ = lean_ctor_get(v_q_58_, 1);
lean_inc_ref(v_mass_72_);
lean_inc(v_head_63_);
v___x_73_ = lean_apply_1(v_mass_72_, v_head_63_);
lean_inc_ref(v_psi_59_);
v___x_74_ = lean_apply_1(v_psi_59_, v_head_63_);
lean_inc_n(v_lg_71_, 2);
v___x_75_ = lean_apply_1(v_lg_71_, v___x_74_);
lean_inc_ref(v___x_73_);
v___x_76_ = lean_apply_1(v_lg_71_, v___x_73_);
lean_inc(v_neg_69_);
v___x_77_ = lean_apply_1(v_neg_69_, v___x_76_);
lean_inc(v_add_68_);
v___x_78_ = lean_apply_2(v_add_68_, v___x_75_, v___x_77_);
lean_inc(v_smul_70_);
v___x_79_ = lean_apply_2(v_smul_70_, v___x_73_, v___x_78_);
if (v_isShared_67_ == 0)
{
lean_ctor_set(v___x_66_, 1, v_a_61_);
lean_ctor_set(v___x_66_, 0, v___x_79_);
v___x_81_ = v___x_66_;
goto v_reusejp_80_;
}
else
{
lean_object* v_reuseFailAlloc_83_; 
v_reuseFailAlloc_83_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_83_, 0, v___x_79_);
lean_ctor_set(v_reuseFailAlloc_83_, 1, v_a_61_);
v___x_81_ = v_reuseFailAlloc_83_;
goto v_reusejp_80_;
}
v_reusejp_80_:
{
v_a_60_ = v_tail_64_;
v_a_61_ = v___x_81_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_elbo___redArg(lean_object* v_S_85_, lean_object* v_q_86_, lean_object* v_psi_87_){
_start:
{
lean_object* v_domain_88_; lean_object* v___x_89_; lean_object* v___x_90_; lean_object* v___x_91_; 
v_domain_88_ = lean_ctor_get(v_q_86_, 0);
lean_inc(v_domain_88_);
v___x_89_ = lean_box(0);
lean_inc_ref(v_S_85_);
v___x_90_ = lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0___redArg(v_S_85_, v_q_86_, v_psi_87_, v_domain_88_, v___x_89_);
v___x_91_ = lp_PrnCore_logSum(v_S_85_, v___x_90_);
return v___x_91_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_elbo(lean_object* v_S_92_, lean_object* v_00_u03b1_93_, lean_object* v_q_94_, lean_object* v_psi_95_){
_start:
{
lean_object* v___x_96_; 
v___x_96_ = lp_PrnCore_elbo___redArg(v_S_92_, v_q_94_, v_psi_95_);
return v___x_96_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0(lean_object* v_00_u03b1_97_, lean_object* v_S_98_, lean_object* v_q_99_, lean_object* v_psi_100_, lean_object* v_a_101_, lean_object* v_a_102_){
_start:
{
lean_object* v___x_103_; 
v___x_103_ = lp_PrnCore_List_mapTR_loop___at___00elbo_spec__0___redArg(v_S_98_, v_q_99_, v_psi_100_, v_a_101_, v_a_102_);
return v___x_103_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Probability_KL(uint8_t builtin) {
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
