// Lean compiler output
// Module: PrnCore.Foundations
// Imports: public import Init public meta import Init public import Init.Data.Rat.Lemmas public import Init.Data.Rat.Basic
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
uint8_t lean_nat_dec_eq(lean_object*, lean_object*);
lean_object* lean_nat_sub(lean_object*, lean_object*);
lean_object* lean_array_to_list(lean_object*);
lean_object* lean_mk_empty_array_with_capacity(lean_object*);
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* l_List_foldl___at___00Array_appendList_spec__0___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_valuesN(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_valuesN___boxed(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00assignments_spec__0(lean_object*, lean_object*, lean_object*);
static const lean_array_object lp_PrnCore_assignments___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_array_object) + sizeof(void*)*0, .m_other = 0, .m_tag = 246}, .m_size = 0, .m_capacity = 0, .m_data = {}};
static const lean_object* lp_PrnCore_assignments___closed__0 = (const lean_object*)&lp_PrnCore_assignments___closed__0_value;
LEAN_EXPORT lean_object* lp_PrnCore_assignments(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00assignments_spec__1(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___redArg___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___boxed(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__assignments_match__1_splitter___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__assignments_match__1_splitter(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_valuesN(lean_object* v_x_1_){
_start:
{
lean_object* v_zero_2_; uint8_t v_isZero_3_; 
v_zero_2_ = lean_unsigned_to_nat(0u);
v_isZero_3_ = lean_nat_dec_eq(v_x_1_, v_zero_2_);
if (v_isZero_3_ == 1)
{
lean_object* v___x_4_; 
v___x_4_ = lean_box(0);
return v___x_4_;
}
else
{
lean_object* v_one_5_; lean_object* v_n_6_; lean_object* v___x_7_; lean_object* v___x_8_; 
v_one_5_ = lean_unsigned_to_nat(1u);
v_n_6_ = lean_nat_sub(v_x_1_, v_one_5_);
v___x_7_ = lp_PrnCore_valuesN(v_n_6_);
v___x_8_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v___x_8_, 0, v_n_6_);
lean_ctor_set(v___x_8_, 1, v___x_7_);
return v___x_8_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_valuesN___boxed(lean_object* v_x_9_){
_start:
{
lean_object* v_res_10_; 
v_res_10_ = lp_PrnCore_valuesN(v_x_9_);
lean_dec(v_x_9_);
return v_res_10_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00assignments_spec__0(lean_object* v_v_11_, lean_object* v_a_12_, lean_object* v_a_13_){
_start:
{
if (lean_obj_tag(v_a_12_) == 0)
{
lean_object* v___x_14_; 
lean_dec(v_v_11_);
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
lean_object* v___x_21_; 
lean_inc(v_v_11_);
if (v_isShared_19_ == 0)
{
lean_ctor_set(v___x_18_, 1, v_head_15_);
lean_ctor_set(v___x_18_, 0, v_v_11_);
v___x_21_ = v___x_18_;
goto v_reusejp_20_;
}
else
{
lean_object* v_reuseFailAlloc_24_; 
v_reuseFailAlloc_24_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_24_, 0, v_v_11_);
lean_ctor_set(v_reuseFailAlloc_24_, 1, v_head_15_);
v___x_21_ = v_reuseFailAlloc_24_;
goto v_reusejp_20_;
}
v_reusejp_20_:
{
lean_object* v___x_22_; 
v___x_22_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v___x_22_, 0, v___x_21_);
lean_ctor_set(v___x_22_, 1, v_a_13_);
v_a_12_ = v_tail_16_;
v_a_13_ = v___x_22_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_assignments(lean_object* v_x_28_){
_start:
{
if (lean_obj_tag(v_x_28_) == 0)
{
lean_object* v___x_29_; lean_object* v___x_30_; 
v___x_29_ = lean_box(0);
v___x_30_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v___x_30_, 0, v_x_28_);
lean_ctor_set(v___x_30_, 1, v___x_29_);
return v___x_30_;
}
else
{
lean_object* v_head_31_; lean_object* v_tail_32_; lean_object* v___x_33_; lean_object* v___x_34_; lean_object* v___x_35_; 
v_head_31_ = lean_ctor_get(v_x_28_, 0);
lean_inc(v_head_31_);
v_tail_32_ = lean_ctor_get(v_x_28_, 1);
lean_inc(v_tail_32_);
lean_dec_ref_known(v_x_28_, 2);
v___x_33_ = lp_PrnCore_valuesN(v_head_31_);
lean_dec(v_head_31_);
v___x_34_ = ((lean_object*)(lp_PrnCore_assignments___closed__0));
v___x_35_ = lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00assignments_spec__1(v_tail_32_, v___x_33_, v___x_34_);
return v___x_35_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00assignments_spec__1(lean_object* v_tail_36_, lean_object* v_a_37_, lean_object* v_a_38_){
_start:
{
if (lean_obj_tag(v_a_37_) == 0)
{
lean_object* v___x_39_; 
lean_dec(v_tail_36_);
v___x_39_ = lean_array_to_list(v_a_38_);
return v___x_39_;
}
else
{
lean_object* v_head_40_; lean_object* v_tail_41_; lean_object* v___x_42_; lean_object* v___x_43_; lean_object* v___x_44_; lean_object* v___x_45_; 
v_head_40_ = lean_ctor_get(v_a_37_, 0);
lean_inc(v_head_40_);
v_tail_41_ = lean_ctor_get(v_a_37_, 1);
lean_inc(v_tail_41_);
lean_dec_ref_known(v_a_37_, 2);
lean_inc(v_tail_36_);
v___x_42_ = lp_PrnCore_assignments(v_tail_36_);
v___x_43_ = lean_box(0);
v___x_44_ = lp_PrnCore_List_mapTR_loop___at___00assignments_spec__0(v_head_40_, v___x_42_, v___x_43_);
v___x_45_ = l_List_foldl___at___00Array_appendList_spec__0___redArg(v_a_38_, v___x_44_);
v_a_37_ = v_tail_41_;
v_a_38_ = v___x_45_;
goto _start;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___redArg(lean_object* v_x_47_, lean_object* v_h__1_48_, lean_object* v_h__2_49_){
_start:
{
lean_object* v_zero_50_; uint8_t v_isZero_51_; 
v_zero_50_ = lean_unsigned_to_nat(0u);
v_isZero_51_ = lean_nat_dec_eq(v_x_47_, v_zero_50_);
if (v_isZero_51_ == 1)
{
lean_object* v___x_52_; lean_object* v___x_53_; 
lean_dec(v_h__2_49_);
v___x_52_ = lean_box(0);
v___x_53_ = lean_apply_1(v_h__1_48_, v___x_52_);
return v___x_53_;
}
else
{
lean_object* v_one_54_; lean_object* v_n_55_; lean_object* v___x_56_; 
lean_dec(v_h__1_48_);
v_one_54_ = lean_unsigned_to_nat(1u);
v_n_55_ = lean_nat_sub(v_x_47_, v_one_54_);
v___x_56_ = lean_apply_1(v_h__2_49_, v_n_55_);
return v___x_56_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___redArg___boxed(lean_object* v_x_57_, lean_object* v_h__1_58_, lean_object* v_h__2_59_){
_start:
{
lean_object* v_res_60_; 
v_res_60_ = lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___redArg(v_x_57_, v_h__1_58_, v_h__2_59_);
lean_dec(v_x_57_);
return v_res_60_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter(lean_object* v_motive_61_, lean_object* v_x_62_, lean_object* v_h__1_63_, lean_object* v_h__2_64_){
_start:
{
lean_object* v_zero_65_; uint8_t v_isZero_66_; 
v_zero_65_ = lean_unsigned_to_nat(0u);
v_isZero_66_ = lean_nat_dec_eq(v_x_62_, v_zero_65_);
if (v_isZero_66_ == 1)
{
lean_object* v___x_67_; lean_object* v___x_68_; 
lean_dec(v_h__2_64_);
v___x_67_ = lean_box(0);
v___x_68_ = lean_apply_1(v_h__1_63_, v___x_67_);
return v___x_68_;
}
else
{
lean_object* v_one_69_; lean_object* v_n_70_; lean_object* v___x_71_; 
lean_dec(v_h__1_63_);
v_one_69_ = lean_unsigned_to_nat(1u);
v_n_70_ = lean_nat_sub(v_x_62_, v_one_69_);
v___x_71_ = lean_apply_1(v_h__2_64_, v_n_70_);
return v___x_71_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter___boxed(lean_object* v_motive_72_, lean_object* v_x_73_, lean_object* v_h__1_74_, lean_object* v_h__2_75_){
_start:
{
lean_object* v_res_76_; 
v_res_76_ = lp_PrnCore___private_PrnCore_Foundations_0__valuesN_match__1_splitter(v_motive_72_, v_x_73_, v_h__1_74_, v_h__2_75_);
lean_dec(v_x_73_);
return v_res_76_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__assignments_match__1_splitter___redArg(lean_object* v_x_77_, lean_object* v_h__1_78_, lean_object* v_h__2_79_){
_start:
{
if (lean_obj_tag(v_x_77_) == 0)
{
lean_object* v___x_80_; lean_object* v___x_81_; 
lean_dec(v_h__2_79_);
v___x_80_ = lean_box(0);
v___x_81_ = lean_apply_1(v_h__1_78_, v___x_80_);
return v___x_81_;
}
else
{
lean_object* v_head_82_; lean_object* v_tail_83_; lean_object* v___x_84_; 
lean_dec(v_h__1_78_);
v_head_82_ = lean_ctor_get(v_x_77_, 0);
lean_inc(v_head_82_);
v_tail_83_ = lean_ctor_get(v_x_77_, 1);
lean_inc(v_tail_83_);
lean_dec_ref_known(v_x_77_, 2);
v___x_84_ = lean_apply_2(v_h__2_79_, v_head_82_, v_tail_83_);
return v___x_84_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Foundations_0__assignments_match__1_splitter(lean_object* v_motive_85_, lean_object* v_x_86_, lean_object* v_h__1_87_, lean_object* v_h__2_88_){
_start:
{
if (lean_obj_tag(v_x_86_) == 0)
{
lean_object* v___x_89_; lean_object* v___x_90_; 
lean_dec(v_h__2_88_);
v___x_89_ = lean_box(0);
v___x_90_ = lean_apply_1(v_h__1_87_, v___x_89_);
return v___x_90_;
}
else
{
lean_object* v_head_91_; lean_object* v_tail_92_; lean_object* v___x_93_; 
lean_dec(v_h__1_87_);
v_head_91_ = lean_ctor_get(v_x_86_, 0);
lean_inc(v_head_91_);
v_tail_92_ = lean_ctor_get(v_x_86_, 1);
lean_inc(v_tail_92_);
lean_dec_ref_known(v_x_86_, 2);
v___x_93_ = lean_apply_2(v_h__2_88_, v_head_91_, v_tail_92_);
return v___x_93_;
}
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init_Data_Rat_Lemmas(uint8_t builtin);
lean_object* initialize_Init_Data_Rat_Basic(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Foundations(uint8_t builtin) {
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
res = initialize_Init_Data_Rat_Lemmas(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_Init_Data_Rat_Basic(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
