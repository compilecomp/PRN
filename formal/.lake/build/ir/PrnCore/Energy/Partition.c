// Lean compiler output
// Module: PrnCore.Energy.Partition
// Imports: public import Init public meta import Init public import PrnCore.Basic public import PrnCore.Energy.Energy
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
lean_object* lp_PrnCore_allAssignments(lean_object*);
lean_object* lp_PrnCore_gibbsMass___boxed(lean_object*, lean_object*);
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* l_List_getD___redArg(lean_object*, lean_object*, lean_object*);
uint8_t lean_nat_dec_eq(lean_object*, lean_object*);
lean_object* l_Nat_cast___at___00Dyadic_toRat_spec__0(lean_object*);
lean_object* lp_PrnCore_jointWeight(lean_object*, lean_object*);
lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
lean_object* lp_PrnCore_partitionZ(lean_object*);
lean_object* l_Rat_div(lean_object*, lean_object*);
lean_object* lp_PrnCore_valuesN(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_gibbsIsDistribution___redArg(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_gibbsIsDistribution(lean_object*, lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___boxed(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_exactMarginal(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_exactMarginal___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg___lam__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg___lam__0___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_gibbsIsDistribution___redArg(lean_object* v_g_1_){
_start:
{
lean_object* v___x_2_; lean_object* v___x_3_; lean_object* v___x_4_; 
lean_inc_ref(v_g_1_);
v___x_2_ = lp_PrnCore_allAssignments(v_g_1_);
v___x_3_ = lean_alloc_closure((void*)(lp_PrnCore_gibbsMass___boxed), 2, 1);
lean_closure_set(v___x_3_, 0, v_g_1_);
v___x_4_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_4_, 0, v___x_2_);
lean_ctor_set(v___x_4_, 1, v___x_3_);
return v___x_4_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_gibbsIsDistribution(lean_object* v_g_5_, lean_object* v_hvalid_6_, lean_object* v_hpos_7_){
_start:
{
lean_object* v___x_8_; 
v___x_8_ = lp_PrnCore_gibbsIsDistribution___redArg(v_g_5_);
return v___x_8_;
}
}
static lean_object* _init_lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0(void){
_start:
{
lean_object* v___x_9_; lean_object* v___x_10_; 
v___x_9_ = lean_unsigned_to_nat(0u);
v___x_10_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_9_);
return v___x_10_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0(lean_object* v_i_11_, lean_object* v_a_12_, lean_object* v_g_13_, lean_object* v_a_14_, lean_object* v_a_15_){
_start:
{
if (lean_obj_tag(v_a_14_) == 0)
{
lean_object* v___x_16_; 
lean_dec_ref(v_g_13_);
lean_dec(v_i_11_);
v___x_16_ = l_List_reverse___redArg(v_a_15_);
return v___x_16_;
}
else
{
lean_object* v_head_17_; lean_object* v_tail_18_; lean_object* v___x_20_; uint8_t v_isShared_21_; uint8_t v_isSharedCheck_33_; 
v_head_17_ = lean_ctor_get(v_a_14_, 0);
v_tail_18_ = lean_ctor_get(v_a_14_, 1);
v_isSharedCheck_33_ = !lean_is_exclusive(v_a_14_);
if (v_isSharedCheck_33_ == 0)
{
v___x_20_ = v_a_14_;
v_isShared_21_ = v_isSharedCheck_33_;
goto v_resetjp_19_;
}
else
{
lean_inc(v_tail_18_);
lean_inc(v_head_17_);
lean_dec(v_a_14_);
v___x_20_ = lean_box(0);
v_isShared_21_ = v_isSharedCheck_33_;
goto v_resetjp_19_;
}
v_resetjp_19_:
{
lean_object* v___y_23_; lean_object* v___x_28_; lean_object* v___x_29_; uint8_t v___x_30_; 
v___x_28_ = lean_unsigned_to_nat(0u);
lean_inc(v_i_11_);
v___x_29_ = l_List_getD___redArg(v_head_17_, v_i_11_, v___x_28_);
v___x_30_ = lean_nat_dec_eq(v___x_29_, v_a_12_);
lean_dec(v___x_29_);
if (v___x_30_ == 0)
{
lean_object* v___x_31_; 
lean_dec(v_head_17_);
v___x_31_ = lean_obj_once(&lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0, &lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0_once, _init_lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___closed__0);
v___y_23_ = v___x_31_;
goto v___jp_22_;
}
else
{
lean_object* v___x_32_; 
lean_inc_ref(v_g_13_);
v___x_32_ = lp_PrnCore_jointWeight(v_g_13_, v_head_17_);
lean_dec(v_head_17_);
v___y_23_ = v___x_32_;
goto v___jp_22_;
}
v___jp_22_:
{
lean_object* v___x_25_; 
if (v_isShared_21_ == 0)
{
lean_ctor_set(v___x_20_, 1, v_a_15_);
lean_ctor_set(v___x_20_, 0, v___y_23_);
v___x_25_ = v___x_20_;
goto v_reusejp_24_;
}
else
{
lean_object* v_reuseFailAlloc_27_; 
v_reuseFailAlloc_27_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_27_, 0, v___y_23_);
lean_ctor_set(v_reuseFailAlloc_27_, 1, v_a_15_);
v___x_25_ = v_reuseFailAlloc_27_;
goto v_reusejp_24_;
}
v_reusejp_24_:
{
v_a_14_ = v_tail_18_;
v_a_15_ = v___x_25_;
goto _start;
}
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0___boxed(lean_object* v_i_34_, lean_object* v_a_35_, lean_object* v_g_36_, lean_object* v_a_37_, lean_object* v_a_38_){
_start:
{
lean_object* v_res_39_; 
v_res_39_ = lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0(v_i_34_, v_a_35_, v_g_36_, v_a_37_, v_a_38_);
lean_dec(v_a_35_);
return v_res_39_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_exactMarginal(lean_object* v_g_40_, lean_object* v_i_41_, lean_object* v_a_42_){
_start:
{
lean_object* v___x_43_; lean_object* v___x_44_; lean_object* v___x_45_; lean_object* v___x_46_; 
lean_inc_ref(v_g_40_);
v___x_43_ = lp_PrnCore_allAssignments(v_g_40_);
v___x_44_ = lean_box(0);
v___x_45_ = lp_PrnCore_List_mapTR_loop___at___00exactMarginal_spec__0(v_i_41_, v_a_42_, v_g_40_, v___x_43_, v___x_44_);
v___x_46_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_45_);
return v___x_46_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_exactMarginal___boxed(lean_object* v_g_47_, lean_object* v_i_48_, lean_object* v_a_49_){
_start:
{
lean_object* v_res_50_; 
v_res_50_ = lp_PrnCore_exactMarginal(v_g_47_, v_i_48_, v_a_49_);
lean_dec(v_a_49_);
return v_res_50_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg___lam__0(lean_object* v_g_51_, lean_object* v_i_52_, lean_object* v_a_53_){
_start:
{
lean_object* v___x_54_; lean_object* v___x_55_; lean_object* v___x_56_; 
lean_inc_ref(v_g_51_);
v___x_54_ = lp_PrnCore_exactMarginal(v_g_51_, v_i_52_, v_a_53_);
v___x_55_ = lp_PrnCore_partitionZ(v_g_51_);
v___x_56_ = l_Rat_div(v___x_54_, v___x_55_);
lean_dec_ref(v___x_54_);
return v___x_56_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg___lam__0___boxed(lean_object* v_g_57_, lean_object* v_i_58_, lean_object* v_a_59_){
_start:
{
lean_object* v_res_60_; 
v_res_60_ = lp_PrnCore_marginalIsDistribution___redArg___lam__0(v_g_57_, v_i_58_, v_a_59_);
lean_dec(v_a_59_);
return v_res_60_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution___redArg(lean_object* v_g_61_, lean_object* v_i_62_){
_start:
{
lean_object* v_domains_63_; lean_object* v___f_64_; lean_object* v___x_65_; lean_object* v___x_66_; lean_object* v___x_67_; lean_object* v___x_68_; 
v_domains_63_ = lean_ctor_get(v_g_61_, 0);
lean_inc(v_domains_63_);
lean_inc(v_i_62_);
v___f_64_ = lean_alloc_closure((void*)(lp_PrnCore_marginalIsDistribution___redArg___lam__0___boxed), 3, 2);
lean_closure_set(v___f_64_, 0, v_g_61_);
lean_closure_set(v___f_64_, 1, v_i_62_);
v___x_65_ = lean_unsigned_to_nat(0u);
v___x_66_ = l_List_getD___redArg(v_domains_63_, v_i_62_, v___x_65_);
lean_dec(v_domains_63_);
v___x_67_ = lp_PrnCore_valuesN(v___x_66_);
lean_dec(v___x_66_);
v___x_68_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_68_, 0, v___x_67_);
lean_ctor_set(v___x_68_, 1, v___f_64_);
return v___x_68_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalIsDistribution(lean_object* v_g_69_, lean_object* v_hvalid_70_, lean_object* v_hpos_71_, lean_object* v_i_72_, lean_object* v_hi_73_){
_start:
{
lean_object* v___x_74_; 
v___x_74_ = lp_PrnCore_marginalIsDistribution___redArg(v_g_69_, v_i_72_);
return v___x_74_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Energy_Energy(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Energy_Partition(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Energy_Energy(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
