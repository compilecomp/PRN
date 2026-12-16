// Lean compiler output
// Module: PrnCore.Graph.FactorGraph
// Imports: public import Init public meta import Init public import PrnCore.Graph.Scope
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
lean_object* lean_nat_add(lean_object*, lean_object*);
lean_object* lean_array_to_list(lean_object*);
lean_object* l_List_foldl___at___00Array_appendList_spec__0___redArg(lean_object*, lean_object*);
uint8_t lean_nat_dec_eq(lean_object*, lean_object*);
lean_object* lean_nat_sub(lean_object*, lean_object*);
lean_object* lean_mk_empty_array_with_capacity(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_indexFactors(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_getFactor(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_getFactor___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00edgesOf_spec__1(lean_object*, lean_object*);
static const lean_array_object lp_PrnCore_edgesOf___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_array_object) + sizeof(void*)*0, .m_other = 0, .m_tag = 246}, .m_size = 0, .m_capacity = 0, .m_data = {}};
static const lean_object* lp_PrnCore_edgesOf___closed__0 = (const lean_object*)&lp_PrnCore_edgesOf___closed__0_value;
LEAN_EXPORT lean_object* lp_PrnCore_edgesOf(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_graphEdges(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Graph_FactorGraph_0__indexFactors_match__1_splitter___redArg(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Graph_FactorGraph_0__indexFactors_match__1_splitter(lean_object*, lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_indexFactors(lean_object* v_x_1_, lean_object* v_x_2_){
_start:
{
if (lean_obj_tag(v_x_1_) == 0)
{
lean_object* v___x_3_; 
lean_dec(v_x_2_);
v___x_3_ = lean_box(0);
return v___x_3_;
}
else
{
lean_object* v_head_4_; lean_object* v_tail_5_; lean_object* v___x_7_; uint8_t v_isShared_8_; uint8_t v_isSharedCheck_16_; 
v_head_4_ = lean_ctor_get(v_x_1_, 0);
v_tail_5_ = lean_ctor_get(v_x_1_, 1);
v_isSharedCheck_16_ = !lean_is_exclusive(v_x_1_);
if (v_isSharedCheck_16_ == 0)
{
v___x_7_ = v_x_1_;
v_isShared_8_ = v_isSharedCheck_16_;
goto v_resetjp_6_;
}
else
{
lean_inc(v_tail_5_);
lean_inc(v_head_4_);
lean_dec(v_x_1_);
v___x_7_ = lean_box(0);
v_isShared_8_ = v_isSharedCheck_16_;
goto v_resetjp_6_;
}
v_resetjp_6_:
{
lean_object* v___x_9_; lean_object* v___x_10_; lean_object* v___x_11_; lean_object* v___x_12_; lean_object* v___x_14_; 
lean_inc(v_x_2_);
v___x_9_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_9_, 0, v_x_2_);
lean_ctor_set(v___x_9_, 1, v_head_4_);
v___x_10_ = lean_unsigned_to_nat(1u);
v___x_11_ = lean_nat_add(v_x_2_, v___x_10_);
lean_dec(v_x_2_);
v___x_12_ = lp_PrnCore_indexFactors(v_tail_5_, v___x_11_);
if (v_isShared_8_ == 0)
{
lean_ctor_set(v___x_7_, 1, v___x_12_);
lean_ctor_set(v___x_7_, 0, v___x_9_);
v___x_14_ = v___x_7_;
goto v_reusejp_13_;
}
else
{
lean_object* v_reuseFailAlloc_15_; 
v_reuseFailAlloc_15_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_15_, 0, v___x_9_);
lean_ctor_set(v_reuseFailAlloc_15_, 1, v___x_12_);
v___x_14_ = v_reuseFailAlloc_15_;
goto v_reusejp_13_;
}
v_reusejp_13_:
{
return v___x_14_;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_getFactor(lean_object* v_x_17_, lean_object* v_x_18_){
_start:
{
if (lean_obj_tag(v_x_17_) == 0)
{
lean_object* v___x_19_; 
lean_dec(v_x_18_);
v___x_19_ = lean_box(0);
return v___x_19_;
}
else
{
lean_object* v_head_20_; lean_object* v_tail_21_; lean_object* v_zero_22_; uint8_t v_isZero_23_; 
v_head_20_ = lean_ctor_get(v_x_17_, 0);
v_tail_21_ = lean_ctor_get(v_x_17_, 1);
v_zero_22_ = lean_unsigned_to_nat(0u);
v_isZero_23_ = lean_nat_dec_eq(v_x_18_, v_zero_22_);
if (v_isZero_23_ == 1)
{
lean_object* v___x_24_; 
lean_dec(v_x_18_);
lean_inc(v_head_20_);
v___x_24_ = lean_alloc_ctor(1, 1, 0);
lean_ctor_set(v___x_24_, 0, v_head_20_);
return v___x_24_;
}
else
{
lean_object* v_one_25_; lean_object* v_n_26_; 
v_one_25_ = lean_unsigned_to_nat(1u);
v_n_26_ = lean_nat_sub(v_x_18_, v_one_25_);
lean_dec(v_x_18_);
v_x_17_ = v_tail_21_;
v_x_18_ = v_n_26_;
goto _start;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_getFactor___boxed(lean_object* v_x_28_, lean_object* v_x_29_){
_start:
{
lean_object* v_res_30_; 
v_res_30_ = lp_PrnCore_getFactor(v_x_28_, v_x_29_);
lean_dec(v_x_28_);
return v_res_30_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0(lean_object* v_kf_31_, lean_object* v_a_32_, lean_object* v_a_33_){
_start:
{
if (lean_obj_tag(v_a_32_) == 0)
{
lean_object* v___x_34_; 
v___x_34_ = l_List_reverse___redArg(v_a_33_);
return v___x_34_;
}
else
{
lean_object* v_head_35_; lean_object* v_tail_36_; lean_object* v___x_38_; uint8_t v_isShared_39_; uint8_t v_isSharedCheck_46_; 
v_head_35_ = lean_ctor_get(v_a_32_, 0);
v_tail_36_ = lean_ctor_get(v_a_32_, 1);
v_isSharedCheck_46_ = !lean_is_exclusive(v_a_32_);
if (v_isSharedCheck_46_ == 0)
{
v___x_38_ = v_a_32_;
v_isShared_39_ = v_isSharedCheck_46_;
goto v_resetjp_37_;
}
else
{
lean_inc(v_tail_36_);
lean_inc(v_head_35_);
lean_dec(v_a_32_);
v___x_38_ = lean_box(0);
v_isShared_39_ = v_isSharedCheck_46_;
goto v_resetjp_37_;
}
v_resetjp_37_:
{
lean_object* v_fst_40_; lean_object* v___x_41_; lean_object* v___x_43_; 
v_fst_40_ = lean_ctor_get(v_kf_31_, 0);
lean_inc(v_fst_40_);
v___x_41_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_41_, 0, v_head_35_);
lean_ctor_set(v___x_41_, 1, v_fst_40_);
if (v_isShared_39_ == 0)
{
lean_ctor_set(v___x_38_, 1, v_a_33_);
lean_ctor_set(v___x_38_, 0, v___x_41_);
v___x_43_ = v___x_38_;
goto v_reusejp_42_;
}
else
{
lean_object* v_reuseFailAlloc_45_; 
v_reuseFailAlloc_45_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_45_, 0, v___x_41_);
lean_ctor_set(v_reuseFailAlloc_45_, 1, v_a_33_);
v___x_43_ = v_reuseFailAlloc_45_;
goto v_reusejp_42_;
}
v_reusejp_42_:
{
v_a_32_ = v_tail_36_;
v_a_33_ = v___x_43_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0___boxed(lean_object* v_kf_47_, lean_object* v_a_48_, lean_object* v_a_49_){
_start:
{
lean_object* v_res_50_; 
v_res_50_ = lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0(v_kf_47_, v_a_48_, v_a_49_);
lean_dec_ref(v_kf_47_);
return v_res_50_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00edgesOf_spec__1(lean_object* v_a_51_, lean_object* v_a_52_){
_start:
{
if (lean_obj_tag(v_a_51_) == 0)
{
lean_object* v___x_53_; 
v___x_53_ = lean_array_to_list(v_a_52_);
return v___x_53_;
}
else
{
lean_object* v_head_54_; lean_object* v_snd_55_; lean_object* v_tail_56_; lean_object* v_scope_57_; lean_object* v___x_58_; lean_object* v___x_59_; lean_object* v___x_60_; 
v_head_54_ = lean_ctor_get(v_a_51_, 0);
lean_inc(v_head_54_);
v_snd_55_ = lean_ctor_get(v_head_54_, 1);
v_tail_56_ = lean_ctor_get(v_a_51_, 1);
lean_inc(v_tail_56_);
lean_dec_ref_known(v_a_51_, 2);
v_scope_57_ = lean_ctor_get(v_snd_55_, 0);
lean_inc(v_scope_57_);
v___x_58_ = lean_box(0);
v___x_59_ = lp_PrnCore_List_mapTR_loop___at___00edgesOf_spec__0(v_head_54_, v_scope_57_, v___x_58_);
lean_dec(v_head_54_);
v___x_60_ = l_List_foldl___at___00Array_appendList_spec__0___redArg(v_a_52_, v___x_59_);
v_a_51_ = v_tail_56_;
v_a_52_ = v___x_60_;
goto _start;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_edgesOf(lean_object* v_fs_64_, lean_object* v_k0_65_){
_start:
{
lean_object* v___x_66_; lean_object* v___x_67_; lean_object* v___x_68_; 
v___x_66_ = lp_PrnCore_indexFactors(v_fs_64_, v_k0_65_);
v___x_67_ = ((lean_object*)(lp_PrnCore_edgesOf___closed__0));
v___x_68_ = lp_PrnCore___private_Init_Data_List_Impl_0__List_flatMapTR_go___at___00edgesOf_spec__1(v___x_66_, v___x_67_);
return v___x_68_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_graphEdges(lean_object* v_g_69_){
_start:
{
lean_object* v_factors_70_; lean_object* v___x_71_; lean_object* v___x_72_; 
v_factors_70_ = lean_ctor_get(v_g_69_, 1);
lean_inc(v_factors_70_);
lean_dec_ref(v_g_69_);
v___x_71_ = lean_unsigned_to_nat(0u);
v___x_72_ = lp_PrnCore_edgesOf(v_factors_70_, v___x_71_);
return v___x_72_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Graph_FactorGraph_0__indexFactors_match__1_splitter___redArg(lean_object* v_x_73_, lean_object* v_x_74_, lean_object* v_h__1_75_, lean_object* v_h__2_76_){
_start:
{
if (lean_obj_tag(v_x_73_) == 0)
{
lean_object* v___x_77_; 
lean_dec(v_h__2_76_);
v___x_77_ = lean_apply_1(v_h__1_75_, v_x_74_);
return v___x_77_;
}
else
{
lean_object* v_head_78_; lean_object* v_tail_79_; lean_object* v___x_80_; 
lean_dec(v_h__1_75_);
v_head_78_ = lean_ctor_get(v_x_73_, 0);
lean_inc(v_head_78_);
v_tail_79_ = lean_ctor_get(v_x_73_, 1);
lean_inc(v_tail_79_);
lean_dec_ref_known(v_x_73_, 2);
v___x_80_ = lean_apply_3(v_h__2_76_, v_head_78_, v_tail_79_, v_x_74_);
return v___x_80_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Graph_FactorGraph_0__indexFactors_match__1_splitter(lean_object* v_motive_81_, lean_object* v_x_82_, lean_object* v_x_83_, lean_object* v_h__1_84_, lean_object* v_h__2_85_){
_start:
{
if (lean_obj_tag(v_x_82_) == 0)
{
lean_object* v___x_86_; 
lean_dec(v_h__2_85_);
v___x_86_ = lean_apply_1(v_h__1_84_, v_x_83_);
return v___x_86_;
}
else
{
lean_object* v_head_87_; lean_object* v_tail_88_; lean_object* v___x_89_; 
lean_dec(v_h__1_84_);
v_head_87_ = lean_ctor_get(v_x_82_, 0);
lean_inc(v_head_87_);
v_tail_88_ = lean_ctor_get(v_x_82_, 1);
lean_inc(v_tail_88_);
lean_dec_ref_known(v_x_82_, 2);
v___x_89_ = lean_apply_3(v_h__2_85_, v_head_87_, v_tail_88_, v_x_83_);
return v___x_89_;
}
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Graph_Scope(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Graph_FactorGraph(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Graph_Scope(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
