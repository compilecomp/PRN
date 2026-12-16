// Lean compiler output
// Module: PrnCore.Probability.Distribution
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
lean_object* l_Nat_cast___at___00Dyadic_toRat_spec__0(lean_object*);
lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
lean_object* l_Rat_div(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___redArg(uint8_t, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___redArg___boxed(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter(lean_object*, uint8_t, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___boxed(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalMass___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_marginalMass(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1(lean_object*, lean_object*, lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_condMass___redArg___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_condMass___redArg___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_condMass___redArg(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_condMass(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_condDist___redArg(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_condDist(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___redArg(uint8_t v_x_1_, lean_object* v_h__1_2_, lean_object* v_h__2_3_){
_start:
{
if (v_x_1_ == 0)
{
lean_object* v___x_4_; lean_object* v___x_5_; 
lean_dec(v_h__1_2_);
v___x_4_ = lean_box(0);
v___x_5_ = lean_apply_1(v_h__2_3_, v___x_4_);
return v___x_5_;
}
else
{
lean_object* v___x_6_; lean_object* v___x_7_; 
lean_dec(v_h__2_3_);
v___x_6_ = lean_box(0);
v___x_7_ = lean_apply_1(v_h__1_2_, v___x_6_);
return v___x_7_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___redArg___boxed(lean_object* v_x_8_, lean_object* v_h__1_9_, lean_object* v_h__2_10_){
_start:
{
uint8_t v_x_24__boxed_11_; lean_object* v_res_12_; 
v_x_24__boxed_11_ = lean_unbox(v_x_8_);
v_res_12_ = lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___redArg(v_x_24__boxed_11_, v_h__1_9_, v_h__2_10_);
return v_res_12_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter(lean_object* v_motive_13_, uint8_t v_x_14_, lean_object* v_h__1_15_, lean_object* v_h__2_16_){
_start:
{
if (v_x_14_ == 0)
{
lean_object* v___x_17_; lean_object* v___x_18_; 
lean_dec(v_h__1_15_);
v___x_17_ = lean_box(0);
v___x_18_ = lean_apply_1(v_h__2_16_, v___x_17_);
return v___x_18_;
}
else
{
lean_object* v___x_19_; lean_object* v___x_20_; 
lean_dec(v_h__2_16_);
v___x_19_ = lean_box(0);
v___x_20_ = lean_apply_1(v_h__1_15_, v___x_19_);
return v___x_20_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter___boxed(lean_object* v_motive_21_, lean_object* v_x_22_, lean_object* v_h__1_23_, lean_object* v_h__2_24_){
_start:
{
uint8_t v_x_35__boxed_25_; lean_object* v_res_26_; 
v_x_35__boxed_25_ = lean_unbox(v_x_22_);
v_res_26_ = lp_PrnCore___private_PrnCore_Probability_Distribution_0__List_filter_match__1_splitter(v_motive_21_, v_x_35__boxed_25_, v_h__1_23_, v_h__2_24_);
return v_res_26_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1___redArg(lean_object* v___x_27_, lean_object* v_a_28_, lean_object* v_a_29_){
_start:
{
if (lean_obj_tag(v_a_28_) == 0)
{
lean_object* v___x_30_; 
lean_dec_ref(v___x_27_);
v___x_30_ = l_List_reverse___redArg(v_a_29_);
return v___x_30_;
}
else
{
lean_object* v_head_31_; lean_object* v_tail_32_; lean_object* v___x_34_; uint8_t v_isShared_35_; uint8_t v_isSharedCheck_41_; 
v_head_31_ = lean_ctor_get(v_a_28_, 0);
v_tail_32_ = lean_ctor_get(v_a_28_, 1);
v_isSharedCheck_41_ = !lean_is_exclusive(v_a_28_);
if (v_isSharedCheck_41_ == 0)
{
v___x_34_ = v_a_28_;
v_isShared_35_ = v_isSharedCheck_41_;
goto v_resetjp_33_;
}
else
{
lean_inc(v_tail_32_);
lean_inc(v_head_31_);
lean_dec(v_a_28_);
v___x_34_ = lean_box(0);
v_isShared_35_ = v_isSharedCheck_41_;
goto v_resetjp_33_;
}
v_resetjp_33_:
{
lean_object* v___x_36_; lean_object* v___x_38_; 
lean_inc_ref(v___x_27_);
v___x_36_ = lean_apply_1(v___x_27_, v_head_31_);
if (v_isShared_35_ == 0)
{
lean_ctor_set(v___x_34_, 1, v_a_29_);
lean_ctor_set(v___x_34_, 0, v___x_36_);
v___x_38_ = v___x_34_;
goto v_reusejp_37_;
}
else
{
lean_object* v_reuseFailAlloc_40_; 
v_reuseFailAlloc_40_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_40_, 0, v___x_36_);
lean_ctor_set(v_reuseFailAlloc_40_, 1, v_a_29_);
v___x_38_ = v_reuseFailAlloc_40_;
goto v_reusejp_37_;
}
v_reusejp_37_:
{
v_a_28_ = v_tail_32_;
v_a_29_ = v___x_38_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0___redArg(lean_object* v_e_42_, lean_object* v_a_43_, lean_object* v_a_44_){
_start:
{
if (lean_obj_tag(v_a_43_) == 0)
{
lean_object* v___x_45_; 
lean_dec_ref(v_e_42_);
v___x_45_ = l_List_reverse___redArg(v_a_44_);
return v___x_45_;
}
else
{
lean_object* v_head_46_; lean_object* v_tail_47_; lean_object* v___x_49_; uint8_t v_isShared_50_; uint8_t v_isSharedCheck_58_; 
v_head_46_ = lean_ctor_get(v_a_43_, 0);
v_tail_47_ = lean_ctor_get(v_a_43_, 1);
v_isSharedCheck_58_ = !lean_is_exclusive(v_a_43_);
if (v_isSharedCheck_58_ == 0)
{
v___x_49_ = v_a_43_;
v_isShared_50_ = v_isSharedCheck_58_;
goto v_resetjp_48_;
}
else
{
lean_inc(v_tail_47_);
lean_inc(v_head_46_);
lean_dec(v_a_43_);
v___x_49_ = lean_box(0);
v_isShared_50_ = v_isSharedCheck_58_;
goto v_resetjp_48_;
}
v_resetjp_48_:
{
lean_object* v___x_51_; uint8_t v___x_52_; 
lean_inc_ref(v_e_42_);
lean_inc(v_head_46_);
v___x_51_ = lean_apply_1(v_e_42_, v_head_46_);
v___x_52_ = lean_unbox(v___x_51_);
if (v___x_52_ == 0)
{
lean_del_object(v___x_49_);
lean_dec(v_head_46_);
v_a_43_ = v_tail_47_;
goto _start;
}
else
{
lean_object* v___x_55_; 
if (v_isShared_50_ == 0)
{
lean_ctor_set(v___x_49_, 1, v_a_44_);
v___x_55_ = v___x_49_;
goto v_reusejp_54_;
}
else
{
lean_object* v_reuseFailAlloc_57_; 
v_reuseFailAlloc_57_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_57_, 0, v_head_46_);
lean_ctor_set(v_reuseFailAlloc_57_, 1, v_a_44_);
v___x_55_ = v_reuseFailAlloc_57_;
goto v_reusejp_54_;
}
v_reusejp_54_:
{
v_a_43_ = v_tail_47_;
v_a_44_ = v___x_55_;
goto _start;
}
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalMass___redArg(lean_object* v_d_59_, lean_object* v_e_60_){
_start:
{
lean_object* v_domain_61_; lean_object* v_mass_62_; lean_object* v___x_63_; lean_object* v___x_64_; lean_object* v___x_65_; lean_object* v___x_66_; 
v_domain_61_ = lean_ctor_get(v_d_59_, 0);
lean_inc(v_domain_61_);
v_mass_62_ = lean_ctor_get(v_d_59_, 1);
lean_inc_ref(v_mass_62_);
lean_dec_ref(v_d_59_);
v___x_63_ = lean_box(0);
v___x_64_ = lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0___redArg(v_e_60_, v_domain_61_, v___x_63_);
v___x_65_ = lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1___redArg(v_mass_62_, v___x_64_, v___x_63_);
v___x_66_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_65_);
return v___x_66_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_marginalMass(lean_object* v_00_u03b1_67_, lean_object* v_d_68_, lean_object* v_e_69_){
_start:
{
lean_object* v___x_70_; 
v___x_70_ = lp_PrnCore_marginalMass___redArg(v_d_68_, v_e_69_);
return v___x_70_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0(lean_object* v_00_u03b1_71_, lean_object* v_e_72_, lean_object* v_a_73_, lean_object* v_a_74_){
_start:
{
lean_object* v___x_75_; 
v___x_75_ = lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0___redArg(v_e_72_, v_a_73_, v_a_74_);
return v___x_75_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1(lean_object* v_00_u03b1_76_, lean_object* v___x_77_, lean_object* v_a_78_, lean_object* v_a_79_){
_start:
{
lean_object* v___x_80_; 
v___x_80_ = lp_PrnCore_List_mapTR_loop___at___00marginalMass_spec__1___redArg(v___x_77_, v_a_78_, v_a_79_);
return v___x_80_;
}
}
static lean_object* _init_lp_PrnCore_condMass___redArg___closed__0(void){
_start:
{
lean_object* v___x_81_; lean_object* v___x_82_; 
v___x_81_ = lean_unsigned_to_nat(0u);
v___x_82_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_81_);
return v___x_82_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_condMass___redArg(lean_object* v_d_83_, lean_object* v_e_84_, lean_object* v_x_85_){
_start:
{
lean_object* v___x_86_; uint8_t v___x_87_; 
lean_inc_ref(v_e_84_);
lean_inc(v_x_85_);
v___x_86_ = lean_apply_1(v_e_84_, v_x_85_);
v___x_87_ = lean_unbox(v___x_86_);
if (v___x_87_ == 0)
{
lean_object* v___x_88_; 
lean_dec(v_x_85_);
lean_dec_ref(v_e_84_);
lean_dec_ref(v_d_83_);
v___x_88_ = lean_obj_once(&lp_PrnCore_condMass___redArg___closed__0, &lp_PrnCore_condMass___redArg___closed__0_once, _init_lp_PrnCore_condMass___redArg___closed__0);
return v___x_88_;
}
else
{
lean_object* v_mass_89_; lean_object* v___x_90_; lean_object* v___x_91_; lean_object* v___x_92_; 
v_mass_89_ = lean_ctor_get(v_d_83_, 1);
lean_inc_ref(v_mass_89_);
v___x_90_ = lean_apply_1(v_mass_89_, v_x_85_);
v___x_91_ = lp_PrnCore_marginalMass___redArg(v_d_83_, v_e_84_);
v___x_92_ = l_Rat_div(v___x_90_, v___x_91_);
lean_dec_ref(v___x_90_);
return v___x_92_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_condMass(lean_object* v_00_u03b1_93_, lean_object* v_d_94_, lean_object* v_e_95_, lean_object* v_x_96_){
_start:
{
lean_object* v___x_97_; 
v___x_97_ = lp_PrnCore_condMass___redArg(v_d_94_, v_e_95_, v_x_96_);
return v___x_97_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_condDist___redArg(lean_object* v_d_98_, lean_object* v_e_99_){
_start:
{
lean_object* v_domain_100_; lean_object* v___x_101_; lean_object* v___x_102_; lean_object* v___x_103_; lean_object* v___x_104_; 
v_domain_100_ = lean_ctor_get(v_d_98_, 0);
v___x_101_ = lean_box(0);
lean_inc(v_domain_100_);
lean_inc_ref(v_e_99_);
v___x_102_ = lp_PrnCore_List_filterTR_loop___at___00marginalMass_spec__0___redArg(v_e_99_, v_domain_100_, v___x_101_);
v___x_103_ = lean_alloc_closure((void*)(lp_PrnCore_condMass), 4, 3);
lean_closure_set(v___x_103_, 0, lean_box(0));
lean_closure_set(v___x_103_, 1, v_d_98_);
lean_closure_set(v___x_103_, 2, v_e_99_);
v___x_104_ = lean_alloc_ctor(0, 2, 0);
lean_ctor_set(v___x_104_, 0, v___x_102_);
lean_ctor_set(v___x_104_, 1, v___x_103_);
return v___x_104_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_condDist(lean_object* v_00_u03b1_105_, lean_object* v_d_106_, lean_object* v_e_107_, lean_object* v_hpos_108_){
_start:
{
lean_object* v___x_109_; 
v___x_109_ = lp_PrnCore_condDist___redArg(v_d_106_, v_e_107_);
return v___x_109_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Probability_Distribution(uint8_t builtin) {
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
