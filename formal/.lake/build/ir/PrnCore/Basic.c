// Lean compiler output
// Module: PrnCore.Basic
// Imports: public import Init public meta import Init public import PrnCore.Foundations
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
lean_object* l_List_getD___redArg(lean_object*, lean_object*, lean_object*);
lean_object* l_Nat_cast___at___00Dyadic_toRat_spec__0(lean_object*);
lean_object* lean_array_mk(lean_object*);
lean_object* lean_array_get_size(lean_object*);
uint8_t lean_nat_dec_lt(lean_object*, lean_object*);
size_t lean_usize_of_nat(lean_object*);
uint8_t lean_usize_dec_eq(size_t, size_t);
size_t lean_usize_sub(size_t, size_t);
lean_object* lean_array_uget_borrowed(lean_object*, size_t);
lean_object* l_Rat_add(lean_object*, lean_object*);
lean_object* lp_PrnCore_assignments(lean_object*);
lean_object* l_Rat_div(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_restrict(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_restrict___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2(lean_object*, size_t, size_t, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2___boxed(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1(lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_jointWeight(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_jointWeight___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_allAssignments(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00partitionZ_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_partitionZ(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_gibbsMass(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_gibbsMass___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0(lean_object* v_a_1_, lean_object* v_a_2_, lean_object* v_a_3_){
_start:
{
if (lean_obj_tag(v_a_2_) == 0)
{
lean_object* v___x_4_; 
v___x_4_ = l_List_reverse___redArg(v_a_3_);
return v___x_4_;
}
else
{
lean_object* v_head_5_; lean_object* v_tail_6_; lean_object* v___x_8_; uint8_t v_isShared_9_; uint8_t v_isSharedCheck_16_; 
v_head_5_ = lean_ctor_get(v_a_2_, 0);
v_tail_6_ = lean_ctor_get(v_a_2_, 1);
v_isSharedCheck_16_ = !lean_is_exclusive(v_a_2_);
if (v_isSharedCheck_16_ == 0)
{
v___x_8_ = v_a_2_;
v_isShared_9_ = v_isSharedCheck_16_;
goto v_resetjp_7_;
}
else
{
lean_inc(v_tail_6_);
lean_inc(v_head_5_);
lean_dec(v_a_2_);
v___x_8_ = lean_box(0);
v_isShared_9_ = v_isSharedCheck_16_;
goto v_resetjp_7_;
}
v_resetjp_7_:
{
lean_object* v___x_10_; lean_object* v___x_11_; lean_object* v___x_13_; 
v___x_10_ = lean_unsigned_to_nat(0u);
v___x_11_ = l_List_getD___redArg(v_a_1_, v_head_5_, v___x_10_);
if (v_isShared_9_ == 0)
{
lean_ctor_set(v___x_8_, 1, v_a_3_);
lean_ctor_set(v___x_8_, 0, v___x_11_);
v___x_13_ = v___x_8_;
goto v_reusejp_12_;
}
else
{
lean_object* v_reuseFailAlloc_15_; 
v_reuseFailAlloc_15_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_15_, 0, v___x_11_);
lean_ctor_set(v_reuseFailAlloc_15_, 1, v_a_3_);
v___x_13_ = v_reuseFailAlloc_15_;
goto v_reusejp_12_;
}
v_reusejp_12_:
{
v_a_2_ = v_tail_6_;
v_a_3_ = v___x_13_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0___boxed(lean_object* v_a_17_, lean_object* v_a_18_, lean_object* v_a_19_){
_start:
{
lean_object* v_res_20_; 
v_res_20_ = lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0(v_a_17_, v_a_18_, v_a_19_);
lean_dec(v_a_17_);
return v_res_20_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_restrict(lean_object* v_a_21_, lean_object* v_scope_22_){
_start:
{
lean_object* v___x_23_; lean_object* v___x_24_; 
v___x_23_ = lean_box(0);
v___x_24_ = lp_PrnCore_List_mapTR_loop___at___00restrict_spec__0(v_a_21_, v_scope_22_, v___x_23_);
return v___x_24_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_restrict___boxed(lean_object* v_a_25_, lean_object* v_scope_26_){
_start:
{
lean_object* v_res_27_; 
v_res_27_ = lp_PrnCore_restrict(v_a_25_, v_scope_26_);
lean_dec(v_a_25_);
return v_res_27_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2(lean_object* v_as_28_, size_t v_i_29_, size_t v_stop_30_, lean_object* v_b_31_){
_start:
{
uint8_t v___x_32_; 
v___x_32_ = lean_usize_dec_eq(v_i_29_, v_stop_30_);
if (v___x_32_ == 0)
{
size_t v___x_33_; size_t v___x_34_; lean_object* v___x_35_; lean_object* v___x_36_; 
v___x_33_ = ((size_t)1ULL);
v___x_34_ = lean_usize_sub(v_i_29_, v___x_33_);
v___x_35_ = lean_array_uget_borrowed(v_as_28_, v___x_34_);
lean_inc(v___x_35_);
v___x_36_ = l_Rat_add(v___x_35_, v_b_31_);
v_i_29_ = v___x_34_;
v_b_31_ = v___x_36_;
goto _start;
}
else
{
return v_b_31_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2___boxed(lean_object* v_as_38_, lean_object* v_i_39_, lean_object* v_stop_40_, lean_object* v_b_41_){
_start:
{
size_t v_i_boxed_42_; size_t v_stop_boxed_43_; lean_object* v_res_44_; 
v_i_boxed_42_ = lean_unbox_usize(v_i_39_);
lean_dec(v_i_39_);
v_stop_boxed_43_ = lean_unbox_usize(v_stop_40_);
lean_dec(v_stop_40_);
v_res_44_ = lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2(v_as_38_, v_i_boxed_42_, v_stop_boxed_43_, v_b_41_);
lean_dec_ref(v_as_38_);
return v_res_44_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1(lean_object* v_init_45_, lean_object* v_l_46_){
_start:
{
lean_object* v___x_47_; lean_object* v___x_48_; lean_object* v___x_49_; uint8_t v___x_50_; 
v___x_47_ = lean_array_mk(v_l_46_);
v___x_48_ = lean_array_get_size(v___x_47_);
v___x_49_ = lean_unsigned_to_nat(0u);
v___x_50_ = lean_nat_dec_lt(v___x_49_, v___x_48_);
if (v___x_50_ == 0)
{
lean_dec_ref(v___x_47_);
return v_init_45_;
}
else
{
size_t v___x_51_; size_t v___x_52_; lean_object* v___x_53_; 
v___x_51_ = lean_usize_of_nat(v___x_48_);
v___x_52_ = ((size_t)0ULL);
v___x_53_ = lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1_spec__2(v___x_47_, v___x_51_, v___x_52_, v_init_45_);
lean_dec_ref(v___x_47_);
return v___x_53_;
}
}
}
static lean_object* _init_lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0(void){
_start:
{
lean_object* v___x_54_; lean_object* v___x_55_; 
v___x_54_ = lean_unsigned_to_nat(0u);
v___x_55_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_54_);
return v___x_55_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object* v_l_56_){
_start:
{
lean_object* v___x_57_; lean_object* v___x_58_; 
v___x_57_ = lean_obj_once(&lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0, &lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0_once, _init_lp_PrnCore_List_sumTR___at___00jointWeight_spec__1___closed__0);
v___x_58_ = lp_PrnCore_List_foldrTR___at___00List_sumTR___at___00jointWeight_spec__1_spec__1(v___x_57_, v_l_56_);
return v___x_58_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(lean_object* v_a_59_, lean_object* v_a_60_, lean_object* v_a_61_){
_start:
{
if (lean_obj_tag(v_a_60_) == 0)
{
lean_object* v___x_62_; 
v___x_62_ = l_List_reverse___redArg(v_a_61_);
return v___x_62_;
}
else
{
lean_object* v_head_63_; lean_object* v_tail_64_; lean_object* v___x_66_; uint8_t v_isShared_67_; uint8_t v_isSharedCheck_76_; 
v_head_63_ = lean_ctor_get(v_a_60_, 0);
v_tail_64_ = lean_ctor_get(v_a_60_, 1);
v_isSharedCheck_76_ = !lean_is_exclusive(v_a_60_);
if (v_isSharedCheck_76_ == 0)
{
v___x_66_ = v_a_60_;
v_isShared_67_ = v_isSharedCheck_76_;
goto v_resetjp_65_;
}
else
{
lean_inc(v_tail_64_);
lean_inc(v_head_63_);
lean_dec(v_a_60_);
v___x_66_ = lean_box(0);
v_isShared_67_ = v_isSharedCheck_76_;
goto v_resetjp_65_;
}
v_resetjp_65_:
{
lean_object* v_scope_68_; lean_object* v_weight_69_; lean_object* v___x_70_; lean_object* v___x_71_; lean_object* v___x_73_; 
v_scope_68_ = lean_ctor_get(v_head_63_, 0);
lean_inc(v_scope_68_);
v_weight_69_ = lean_ctor_get(v_head_63_, 1);
lean_inc_ref(v_weight_69_);
lean_dec(v_head_63_);
v___x_70_ = lp_PrnCore_restrict(v_a_59_, v_scope_68_);
v___x_71_ = lean_apply_1(v_weight_69_, v___x_70_);
if (v_isShared_67_ == 0)
{
lean_ctor_set(v___x_66_, 1, v_a_61_);
lean_ctor_set(v___x_66_, 0, v___x_71_);
v___x_73_ = v___x_66_;
goto v_reusejp_72_;
}
else
{
lean_object* v_reuseFailAlloc_75_; 
v_reuseFailAlloc_75_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_75_, 0, v___x_71_);
lean_ctor_set(v_reuseFailAlloc_75_, 1, v_a_61_);
v___x_73_ = v_reuseFailAlloc_75_;
goto v_reusejp_72_;
}
v_reusejp_72_:
{
v_a_60_ = v_tail_64_;
v_a_61_ = v___x_73_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0___boxed(lean_object* v_a_77_, lean_object* v_a_78_, lean_object* v_a_79_){
_start:
{
lean_object* v_res_80_; 
v_res_80_ = lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(v_a_77_, v_a_78_, v_a_79_);
lean_dec(v_a_77_);
return v_res_80_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_jointWeight(lean_object* v_g_81_, lean_object* v_a_82_){
_start:
{
lean_object* v_factors_83_; lean_object* v___x_84_; lean_object* v___x_85_; lean_object* v___x_86_; 
v_factors_83_ = lean_ctor_get(v_g_81_, 1);
lean_inc(v_factors_83_);
lean_dec_ref(v_g_81_);
v___x_84_ = lean_box(0);
v___x_85_ = lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(v_a_82_, v_factors_83_, v___x_84_);
v___x_86_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_85_);
return v___x_86_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_jointWeight___boxed(lean_object* v_g_87_, lean_object* v_a_88_){
_start:
{
lean_object* v_res_89_; 
v_res_89_ = lp_PrnCore_jointWeight(v_g_87_, v_a_88_);
lean_dec(v_a_88_);
return v_res_89_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_allAssignments(lean_object* v_g_90_){
_start:
{
lean_object* v_domains_91_; lean_object* v___x_92_; 
v_domains_91_ = lean_ctor_get(v_g_90_, 0);
lean_inc(v_domains_91_);
lean_dec_ref(v_g_90_);
v___x_92_ = lp_PrnCore_assignments(v_domains_91_);
return v___x_92_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00partitionZ_spec__0(lean_object* v_g_93_, lean_object* v_a_94_, lean_object* v_a_95_){
_start:
{
if (lean_obj_tag(v_a_94_) == 0)
{
lean_object* v___x_96_; 
lean_dec_ref(v_g_93_);
v___x_96_ = l_List_reverse___redArg(v_a_95_);
return v___x_96_;
}
else
{
lean_object* v_head_97_; lean_object* v_tail_98_; lean_object* v___x_100_; uint8_t v_isShared_101_; uint8_t v_isSharedCheck_107_; 
v_head_97_ = lean_ctor_get(v_a_94_, 0);
v_tail_98_ = lean_ctor_get(v_a_94_, 1);
v_isSharedCheck_107_ = !lean_is_exclusive(v_a_94_);
if (v_isSharedCheck_107_ == 0)
{
v___x_100_ = v_a_94_;
v_isShared_101_ = v_isSharedCheck_107_;
goto v_resetjp_99_;
}
else
{
lean_inc(v_tail_98_);
lean_inc(v_head_97_);
lean_dec(v_a_94_);
v___x_100_ = lean_box(0);
v_isShared_101_ = v_isSharedCheck_107_;
goto v_resetjp_99_;
}
v_resetjp_99_:
{
lean_object* v___x_102_; lean_object* v___x_104_; 
lean_inc_ref(v_g_93_);
v___x_102_ = lp_PrnCore_jointWeight(v_g_93_, v_head_97_);
lean_dec(v_head_97_);
if (v_isShared_101_ == 0)
{
lean_ctor_set(v___x_100_, 1, v_a_95_);
lean_ctor_set(v___x_100_, 0, v___x_102_);
v___x_104_ = v___x_100_;
goto v_reusejp_103_;
}
else
{
lean_object* v_reuseFailAlloc_106_; 
v_reuseFailAlloc_106_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_106_, 0, v___x_102_);
lean_ctor_set(v_reuseFailAlloc_106_, 1, v_a_95_);
v___x_104_ = v_reuseFailAlloc_106_;
goto v_reusejp_103_;
}
v_reusejp_103_:
{
v_a_94_ = v_tail_98_;
v_a_95_ = v___x_104_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_partitionZ(lean_object* v_g_108_){
_start:
{
lean_object* v___x_109_; lean_object* v___x_110_; lean_object* v___x_111_; lean_object* v___x_112_; 
lean_inc_ref(v_g_108_);
v___x_109_ = lp_PrnCore_allAssignments(v_g_108_);
v___x_110_ = lean_box(0);
v___x_111_ = lp_PrnCore_List_mapTR_loop___at___00partitionZ_spec__0(v_g_108_, v___x_109_, v___x_110_);
v___x_112_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_111_);
return v___x_112_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_gibbsMass(lean_object* v_g_113_, lean_object* v_a_114_){
_start:
{
lean_object* v___x_115_; lean_object* v___x_116_; lean_object* v___x_117_; 
lean_inc_ref(v_g_113_);
v___x_115_ = lp_PrnCore_jointWeight(v_g_113_, v_a_114_);
v___x_116_ = lp_PrnCore_partitionZ(v_g_113_);
v___x_117_ = l_Rat_div(v___x_115_, v___x_116_);
lean_dec_ref(v___x_115_);
return v___x_117_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_gibbsMass___boxed(lean_object* v_g_118_, lean_object* v_a_119_){
_start:
{
lean_object* v_res_120_; 
v_res_120_ = lp_PrnCore_gibbsMass(v_g_118_, v_a_119_);
lean_dec(v_a_119_);
return v_res_120_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Foundations(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Foundations(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
