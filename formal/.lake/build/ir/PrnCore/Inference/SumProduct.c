// Lean compiler output
// Module: PrnCore.Inference.SumProduct
// Imports: public import Init public meta import Init public import PrnCore.Energy.Partition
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
lean_object* lp_PrnCore_restrict(lean_object*, lean_object*);
lean_object* l_Nat_cast___at___00Dyadic_toRat_spec__0(lean_object*);
lean_object* l_Rat_mul(lean_object*, lean_object*);
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* lean_nat_sub(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__0(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__1(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_mapShift(lean_object*);
static lean_once_cell_t lp_PrnCore_prodFactors___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_prodFactors___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_prodFactors(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_prodFactors___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_chainWeight(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_chainWeight___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__0(lean_object* v_a_1_, lean_object* v_a_2_){
_start:
{
if (lean_obj_tag(v_a_1_) == 0)
{
lean_object* v___x_3_; 
v___x_3_ = l_List_reverse___redArg(v_a_2_);
return v___x_3_;
}
else
{
lean_object* v_head_4_; lean_object* v_tail_5_; lean_object* v___x_7_; uint8_t v_isShared_8_; uint8_t v_isSharedCheck_15_; 
v_head_4_ = lean_ctor_get(v_a_1_, 0);
v_tail_5_ = lean_ctor_get(v_a_1_, 1);
v_isSharedCheck_15_ = !lean_is_exclusive(v_a_1_);
if (v_isSharedCheck_15_ == 0)
{
v___x_7_ = v_a_1_;
v_isShared_8_ = v_isSharedCheck_15_;
goto v_resetjp_6_;
}
else
{
lean_inc(v_tail_5_);
lean_inc(v_head_4_);
lean_dec(v_a_1_);
v___x_7_ = lean_box(0);
v_isShared_8_ = v_isSharedCheck_15_;
goto v_resetjp_6_;
}
v_resetjp_6_:
{
lean_object* v___x_9_; lean_object* v___x_10_; lean_object* v___x_12_; 
v___x_9_ = lean_unsigned_to_nat(1u);
v___x_10_ = lean_nat_sub(v_head_4_, v___x_9_);
lean_dec(v_head_4_);
if (v_isShared_8_ == 0)
{
lean_ctor_set(v___x_7_, 1, v_a_2_);
lean_ctor_set(v___x_7_, 0, v___x_10_);
v___x_12_ = v___x_7_;
goto v_reusejp_11_;
}
else
{
lean_object* v_reuseFailAlloc_14_; 
v_reuseFailAlloc_14_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_14_, 0, v___x_10_);
lean_ctor_set(v_reuseFailAlloc_14_, 1, v_a_2_);
v___x_12_ = v_reuseFailAlloc_14_;
goto v_reusejp_11_;
}
v_reusejp_11_:
{
v_a_1_ = v_tail_5_;
v_a_2_ = v___x_12_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__1(lean_object* v_a_16_, lean_object* v_a_17_){
_start:
{
if (lean_obj_tag(v_a_16_) == 0)
{
lean_object* v___x_18_; 
v___x_18_ = l_List_reverse___redArg(v_a_17_);
return v___x_18_;
}
else
{
lean_object* v_head_19_; lean_object* v_tail_20_; lean_object* v___x_22_; uint8_t v_isShared_23_; uint8_t v_isSharedCheck_39_; 
v_head_19_ = lean_ctor_get(v_a_16_, 0);
v_tail_20_ = lean_ctor_get(v_a_16_, 1);
v_isSharedCheck_39_ = !lean_is_exclusive(v_a_16_);
if (v_isSharedCheck_39_ == 0)
{
v___x_22_ = v_a_16_;
v_isShared_23_ = v_isSharedCheck_39_;
goto v_resetjp_21_;
}
else
{
lean_inc(v_tail_20_);
lean_inc(v_head_19_);
lean_dec(v_a_16_);
v___x_22_ = lean_box(0);
v_isShared_23_ = v_isSharedCheck_39_;
goto v_resetjp_21_;
}
v_resetjp_21_:
{
lean_object* v_scope_24_; lean_object* v_weight_25_; lean_object* v___x_27_; uint8_t v_isShared_28_; uint8_t v_isSharedCheck_38_; 
v_scope_24_ = lean_ctor_get(v_head_19_, 0);
v_weight_25_ = lean_ctor_get(v_head_19_, 1);
v_isSharedCheck_38_ = !lean_is_exclusive(v_head_19_);
if (v_isSharedCheck_38_ == 0)
{
v___x_27_ = v_head_19_;
v_isShared_28_ = v_isSharedCheck_38_;
goto v_resetjp_26_;
}
else
{
lean_inc(v_weight_25_);
lean_inc(v_scope_24_);
lean_dec(v_head_19_);
v___x_27_ = lean_box(0);
v_isShared_28_ = v_isSharedCheck_38_;
goto v_resetjp_26_;
}
v_resetjp_26_:
{
lean_object* v___x_29_; lean_object* v___x_30_; lean_object* v___x_32_; 
v___x_29_ = lean_box(0);
v___x_30_ = lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__0(v_scope_24_, v___x_29_);
if (v_isShared_28_ == 0)
{
lean_ctor_set(v___x_27_, 0, v___x_30_);
v___x_32_ = v___x_27_;
goto v_reusejp_31_;
}
else
{
lean_object* v_reuseFailAlloc_37_; 
v_reuseFailAlloc_37_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v_reuseFailAlloc_37_, 0, v___x_30_);
lean_ctor_set(v_reuseFailAlloc_37_, 1, v_weight_25_);
v___x_32_ = v_reuseFailAlloc_37_;
goto v_reusejp_31_;
}
v_reusejp_31_:
{
lean_object* v___x_34_; 
if (v_isShared_23_ == 0)
{
lean_ctor_set(v___x_22_, 1, v_a_17_);
lean_ctor_set(v___x_22_, 0, v___x_32_);
v___x_34_ = v___x_22_;
goto v_reusejp_33_;
}
else
{
lean_object* v_reuseFailAlloc_36_; 
v_reuseFailAlloc_36_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_36_, 0, v___x_32_);
lean_ctor_set(v_reuseFailAlloc_36_, 1, v_a_17_);
v___x_34_ = v_reuseFailAlloc_36_;
goto v_reusejp_33_;
}
v_reusejp_33_:
{
v_a_16_ = v_tail_20_;
v_a_17_ = v___x_34_;
goto _start;
}
}
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_mapShift(lean_object* v_fs_40_){
_start:
{
lean_object* v___x_41_; lean_object* v___x_42_; 
v___x_41_ = lean_box(0);
v___x_42_ = lp_PrnCore_List_mapTR_loop___at___00mapShift_spec__1(v_fs_40_, v___x_41_);
return v___x_42_;
}
}
static lean_object* _init_lp_PrnCore_prodFactors___closed__0(void){
_start:
{
lean_object* v___x_43_; lean_object* v___x_44_; 
v___x_43_ = lean_unsigned_to_nat(1u);
v___x_44_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_43_);
return v___x_44_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_prodFactors(lean_object* v_x_45_, lean_object* v_x_46_){
_start:
{
if (lean_obj_tag(v_x_45_) == 0)
{
lean_object* v___x_47_; 
v___x_47_ = lean_obj_once(&lp_PrnCore_prodFactors___closed__0, &lp_PrnCore_prodFactors___closed__0_once, _init_lp_PrnCore_prodFactors___closed__0);
return v___x_47_;
}
else
{
lean_object* v_head_48_; lean_object* v_tail_49_; lean_object* v_scope_50_; lean_object* v_weight_51_; lean_object* v___x_52_; lean_object* v___x_53_; lean_object* v___x_54_; lean_object* v___x_55_; 
v_head_48_ = lean_ctor_get(v_x_45_, 0);
lean_inc(v_head_48_);
v_tail_49_ = lean_ctor_get(v_x_45_, 1);
lean_inc(v_tail_49_);
lean_dec_ref_known(v_x_45_, 2);
v_scope_50_ = lean_ctor_get(v_head_48_, 0);
lean_inc(v_scope_50_);
v_weight_51_ = lean_ctor_get(v_head_48_, 1);
lean_inc_ref(v_weight_51_);
lean_dec(v_head_48_);
v___x_52_ = lp_PrnCore_restrict(v_x_46_, v_scope_50_);
v___x_53_ = lean_apply_1(v_weight_51_, v___x_52_);
v___x_54_ = lp_PrnCore_prodFactors(v_tail_49_, v_x_46_);
v___x_55_ = l_Rat_mul(v___x_53_, v___x_54_);
lean_dec_ref(v___x_53_);
return v___x_55_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_prodFactors___boxed(lean_object* v_x_56_, lean_object* v_x_57_){
_start:
{
lean_object* v_res_58_; 
v_res_58_ = lp_PrnCore_prodFactors(v_x_56_, v_x_57_);
lean_dec(v_x_57_);
return v_res_58_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_chainWeight(lean_object* v_f0_59_, lean_object* v_fs_60_, lean_object* v_l_61_){
_start:
{
lean_object* v_scope_62_; lean_object* v_weight_63_; lean_object* v___x_64_; lean_object* v___x_65_; lean_object* v___x_66_; lean_object* v___x_67_; 
v_scope_62_ = lean_ctor_get(v_f0_59_, 0);
lean_inc(v_scope_62_);
v_weight_63_ = lean_ctor_get(v_f0_59_, 1);
lean_inc_ref(v_weight_63_);
lean_dec_ref(v_f0_59_);
v___x_64_ = lp_PrnCore_restrict(v_l_61_, v_scope_62_);
v___x_65_ = lean_apply_1(v_weight_63_, v___x_64_);
v___x_66_ = lp_PrnCore_prodFactors(v_fs_60_, v_l_61_);
v___x_67_ = l_Rat_mul(v___x_65_, v___x_66_);
lean_dec_ref(v___x_65_);
return v___x_67_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_chainWeight___boxed(lean_object* v_f0_68_, lean_object* v_fs_69_, lean_object* v_l_70_){
_start:
{
lean_object* v_res_71_; 
v_res_71_ = lp_PrnCore_chainWeight(v_f0_68_, v_fs_69_, v_l_70_);
lean_dec(v_l_70_);
return v_res_71_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Energy_Partition(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Inference_SumProduct(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Energy_Partition(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
