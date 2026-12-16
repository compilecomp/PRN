// Lean compiler output
// Module: PrnCore.Regression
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
uint8_t lean_usize_dec_eq(size_t, size_t);
size_t lean_usize_sub(size_t, size_t);
lean_object* lean_array_uget_borrowed(lean_object*, size_t);
lean_object* l_Rat_mul(lean_object*, lean_object*);
lean_object* l_List_reverse___redArg(lean_object*);
lean_object* lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(lean_object*, lean_object*, lean_object*);
lean_object* l_Nat_cast___at___00Dyadic_toRat_spec__0(lean_object*);
lean_object* lean_array_mk(lean_object*);
lean_object* lean_array_get_size(lean_object*);
uint8_t lean_nat_dec_lt(lean_object*, lean_object*);
size_t lean_usize_of_nat(lean_object*);
lean_object* lp_PrnCore_assignments(lean_object*);
lean_object* l_List_getD___redArg(lean_object*, lean_object*, lean_object*);
uint8_t lean_nat_dec_eq(lean_object*, lean_object*);
lean_object* l_Rat_div(lean_object*, lean_object*);
lean_object* lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(lean_object*);
lean_object* lp_PrnCore_allAssignments(lean_object*);
static const lean_ctor_object lp_PrnCore_kDomains___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(2) << 1) | 1)),((lean_object*)(((size_t)(0) << 1) | 1))}};
static const lean_object* lp_PrnCore_kDomains___closed__0 = (const lean_object*)&lp_PrnCore_kDomains___closed__0_value;
static const lean_ctor_object lp_PrnCore_kDomains___closed__1_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(2) << 1) | 1)),((lean_object*)&lp_PrnCore_kDomains___closed__0_value)}};
static const lean_object* lp_PrnCore_kDomains___closed__1 = (const lean_object*)&lp_PrnCore_kDomains___closed__1_value;
static const lean_ctor_object lp_PrnCore_kDomains___closed__2_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(2) << 1) | 1)),((lean_object*)&lp_PrnCore_kDomains___closed__1_value)}};
static const lean_object* lp_PrnCore_kDomains___closed__2 = (const lean_object*)&lp_PrnCore_kDomains___closed__2_value;
LEAN_EXPORT const lean_object* lp_PrnCore_kDomains = (const lean_object*)&lp_PrnCore_kDomains___closed__2_value;
static lean_once_cell_t lp_PrnCore_priorA___lam__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_priorA___lam__0___closed__0;
static lean_once_cell_t lp_PrnCore_priorA___lam__0___closed__1_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_priorA___lam__0___closed__1;
static lean_once_cell_t lp_PrnCore_priorA___lam__0___closed__2_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_priorA___lam__0___closed__2;
static lean_once_cell_t lp_PrnCore_priorA___lam__0___closed__3_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_priorA___lam__0___closed__3;
static lean_once_cell_t lp_PrnCore_priorA___lam__0___closed__4_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_priorA___lam__0___closed__4;
LEAN_EXPORT lean_object* lp_PrnCore_priorA___lam__0(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_priorA___lam__0___boxed(lean_object*, lean_object*);
static const lean_closure_object lp_PrnCore_priorA___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_closure_object) + sizeof(void*)*1, .m_other = 0, .m_tag = 245}, .m_fun = (void*)lp_PrnCore_priorA___lam__0___boxed, .m_arity = 2, .m_num_fixed = 1, .m_objs = {((lean_object*)(((size_t)(0) << 1) | 1))} };
static const lean_object* lp_PrnCore_priorA___closed__0 = (const lean_object*)&lp_PrnCore_priorA___closed__0_value;
static const lean_ctor_object lp_PrnCore_priorA___closed__1_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(0) << 1) | 1)),((lean_object*)(((size_t)(0) << 1) | 1))}};
static const lean_object* lp_PrnCore_priorA___closed__1 = (const lean_object*)&lp_PrnCore_priorA___closed__1_value;
static const lean_ctor_object lp_PrnCore_priorA___closed__2_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 0}, .m_objs = {((lean_object*)&lp_PrnCore_priorA___closed__1_value),((lean_object*)&lp_PrnCore_priorA___closed__0_value)}};
static const lean_object* lp_PrnCore_priorA___closed__2 = (const lean_object*)&lp_PrnCore_priorA___closed__2_value;
LEAN_EXPORT const lean_object* lp_PrnCore_priorA = (const lean_object*)&lp_PrnCore_priorA___closed__2_value;
static lean_once_cell_t lp_PrnCore_cptB___lam__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_cptB___lam__0___closed__0;
static lean_once_cell_t lp_PrnCore_cptB___lam__0___closed__1_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_cptB___lam__0___closed__1;
LEAN_EXPORT lean_object* lp_PrnCore_cptB___lam__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_cptB___lam__0___boxed(lean_object*, lean_object*, lean_object*);
static const lean_closure_object lp_PrnCore_cptB___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_closure_object) + sizeof(void*)*2, .m_other = 0, .m_tag = 245}, .m_fun = (void*)lp_PrnCore_cptB___lam__0___boxed, .m_arity = 3, .m_num_fixed = 2, .m_objs = {((lean_object*)(((size_t)(0) << 1) | 1)),((lean_object*)(((size_t)(1) << 1) | 1))} };
static const lean_object* lp_PrnCore_cptB___closed__0 = (const lean_object*)&lp_PrnCore_cptB___closed__0_value;
static const lean_ctor_object lp_PrnCore_cptB___closed__1_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(1) << 1) | 1)),((lean_object*)(((size_t)(0) << 1) | 1))}};
static const lean_object* lp_PrnCore_cptB___closed__1 = (const lean_object*)&lp_PrnCore_cptB___closed__1_value;
static const lean_ctor_object lp_PrnCore_cptB___closed__2_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(0) << 1) | 1)),((lean_object*)&lp_PrnCore_cptB___closed__1_value)}};
static const lean_object* lp_PrnCore_cptB___closed__2 = (const lean_object*)&lp_PrnCore_cptB___closed__2_value;
static const lean_ctor_object lp_PrnCore_cptB___closed__3_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 0}, .m_objs = {((lean_object*)&lp_PrnCore_cptB___closed__2_value),((lean_object*)&lp_PrnCore_cptB___closed__0_value)}};
static const lean_object* lp_PrnCore_cptB___closed__3 = (const lean_object*)&lp_PrnCore_cptB___closed__3_value;
LEAN_EXPORT const lean_object* lp_PrnCore_cptB = (const lean_object*)&lp_PrnCore_cptB___closed__3_value;
static lean_once_cell_t lp_PrnCore_cptC___lam__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_cptC___lam__0___closed__0;
static lean_once_cell_t lp_PrnCore_cptC___lam__0___closed__1_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_cptC___lam__0___closed__1;
static lean_once_cell_t lp_PrnCore_cptC___lam__0___closed__2_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_cptC___lam__0___closed__2;
LEAN_EXPORT lean_object* lp_PrnCore_cptC___lam__0(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_cptC___lam__0___boxed(lean_object*, lean_object*);
static const lean_closure_object lp_PrnCore_cptC___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_closure_object) + sizeof(void*)*1, .m_other = 0, .m_tag = 245}, .m_fun = (void*)lp_PrnCore_cptC___lam__0___boxed, .m_arity = 2, .m_num_fixed = 1, .m_objs = {((lean_object*)(((size_t)(1) << 1) | 1))} };
static const lean_object* lp_PrnCore_cptC___closed__0 = (const lean_object*)&lp_PrnCore_cptC___closed__0_value;
static const lean_ctor_object lp_PrnCore_cptC___closed__1_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)(((size_t)(1) << 1) | 1)),((lean_object*)&lp_PrnCore_kDomains___closed__0_value)}};
static const lean_object* lp_PrnCore_cptC___closed__1 = (const lean_object*)&lp_PrnCore_cptC___closed__1_value;
static const lean_ctor_object lp_PrnCore_cptC___closed__2_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 0}, .m_objs = {((lean_object*)&lp_PrnCore_cptC___closed__1_value),((lean_object*)&lp_PrnCore_cptC___closed__0_value)}};
static const lean_object* lp_PrnCore_cptC___closed__2 = (const lean_object*)&lp_PrnCore_cptC___closed__2_value;
LEAN_EXPORT const lean_object* lp_PrnCore_cptC = (const lean_object*)&lp_PrnCore_cptC___closed__2_value;
static const lean_ctor_object lp_PrnCore_chainGraph___closed__0_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)&lp_PrnCore_cptC___closed__2_value),((lean_object*)(((size_t)(0) << 1) | 1))}};
static const lean_object* lp_PrnCore_chainGraph___closed__0 = (const lean_object*)&lp_PrnCore_chainGraph___closed__0_value;
static const lean_ctor_object lp_PrnCore_chainGraph___closed__1_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)&lp_PrnCore_cptB___closed__3_value),((lean_object*)&lp_PrnCore_chainGraph___closed__0_value)}};
static const lean_object* lp_PrnCore_chainGraph___closed__1 = (const lean_object*)&lp_PrnCore_chainGraph___closed__1_value;
static const lean_ctor_object lp_PrnCore_chainGraph___closed__2_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 1}, .m_objs = {((lean_object*)&lp_PrnCore_priorA___closed__2_value),((lean_object*)&lp_PrnCore_chainGraph___closed__1_value)}};
static const lean_object* lp_PrnCore_chainGraph___closed__2 = (const lean_object*)&lp_PrnCore_chainGraph___closed__2_value;
static const lean_ctor_object lp_PrnCore_chainGraph___closed__3_value = {.m_header = {.m_rc = 0, .m_cs_sz = sizeof(lean_ctor_object) + sizeof(void*)*2 + 0, .m_other = 2, .m_tag = 0}, .m_objs = {((lean_object*)&lp_PrnCore_kDomains___closed__2_value),((lean_object*)&lp_PrnCore_chainGraph___closed__2_value)}};
static const lean_object* lp_PrnCore_chainGraph___closed__3 = (const lean_object*)&lp_PrnCore_chainGraph___closed__3_value;
LEAN_EXPORT const lean_object* lp_PrnCore_chainGraph = (const lean_object*)&lp_PrnCore_chainGraph___closed__3_value;
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1(lean_object*, size_t, size_t, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1___boxed(lean_object*, lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0(lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_List_prodTR___at___00jointProduct_spec__0(lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_jointProduct(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_jointProduct___boxed(lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00partitionProduct_spec__0(lean_object*, lean_object*, lean_object*);
LEAN_EXPORT lean_object* lp_PrnCore_partitionProduct(lean_object*);
static lean_once_cell_t lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0;
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0(lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_marginalCOne___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_marginalCOne___closed__0;
static lean_once_cell_t lp_PrnCore_marginalCOne___closed__1_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_marginalCOne___closed__1;
static lean_once_cell_t lp_PrnCore_marginalCOne___closed__2_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_marginalCOne___closed__2;
LEAN_EXPORT lean_object* lp_PrnCore_marginalCOne;
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointAOneCOne_spec__0(lean_object*, lean_object*);
static lean_once_cell_t lp_PrnCore_jointAOneCOne___closed__0_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_jointAOneCOne___closed__0;
static lean_once_cell_t lp_PrnCore_jointAOneCOne___closed__1_once = LEAN_ONCE_CELL_INITIALIZER;
static lean_object* lp_PrnCore_jointAOneCOne___closed__1;
LEAN_EXPORT lean_object* lp_PrnCore_jointAOneCOne;
static lean_object* _init_lp_PrnCore_priorA___lam__0___closed__0(void){
_start:
{
lean_object* v___x_11_; lean_object* v___x_12_; 
v___x_11_ = lean_unsigned_to_nat(3u);
v___x_12_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_11_);
return v___x_12_;
}
}
static lean_object* _init_lp_PrnCore_priorA___lam__0___closed__1(void){
_start:
{
lean_object* v___x_13_; lean_object* v___x_14_; 
v___x_13_ = lean_unsigned_to_nat(5u);
v___x_14_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_13_);
return v___x_14_;
}
}
static lean_object* _init_lp_PrnCore_priorA___lam__0___closed__2(void){
_start:
{
lean_object* v___x_15_; lean_object* v___x_16_; lean_object* v___x_17_; 
v___x_15_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__1, &lp_PrnCore_priorA___lam__0___closed__1_once, _init_lp_PrnCore_priorA___lam__0___closed__1);
v___x_16_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__0, &lp_PrnCore_priorA___lam__0___closed__0_once, _init_lp_PrnCore_priorA___lam__0___closed__0);
v___x_17_ = l_Rat_div(v___x_16_, v___x_15_);
return v___x_17_;
}
}
static lean_object* _init_lp_PrnCore_priorA___lam__0___closed__3(void){
_start:
{
lean_object* v___x_18_; lean_object* v___x_19_; 
v___x_18_ = lean_unsigned_to_nat(2u);
v___x_19_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_18_);
return v___x_19_;
}
}
static lean_object* _init_lp_PrnCore_priorA___lam__0___closed__4(void){
_start:
{
lean_object* v___x_20_; lean_object* v___x_21_; lean_object* v___x_22_; 
v___x_20_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__1, &lp_PrnCore_priorA___lam__0___closed__1_once, _init_lp_PrnCore_priorA___lam__0___closed__1);
v___x_21_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__3, &lp_PrnCore_priorA___lam__0___closed__3_once, _init_lp_PrnCore_priorA___lam__0___closed__3);
v___x_22_ = l_Rat_div(v___x_21_, v___x_20_);
return v___x_22_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_priorA___lam__0(lean_object* v___x_23_, lean_object* v_v_24_){
_start:
{
lean_object* v___x_25_; lean_object* v___x_26_; uint8_t v___x_27_; 
lean_inc(v___x_23_);
v___x_25_ = l_List_getD___redArg(v_v_24_, v___x_23_, v___x_23_);
lean_dec(v___x_23_);
v___x_26_ = lean_unsigned_to_nat(1u);
v___x_27_ = lean_nat_dec_eq(v___x_25_, v___x_26_);
lean_dec(v___x_25_);
if (v___x_27_ == 0)
{
lean_object* v___x_28_; 
v___x_28_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__2, &lp_PrnCore_priorA___lam__0___closed__2_once, _init_lp_PrnCore_priorA___lam__0___closed__2);
return v___x_28_;
}
else
{
lean_object* v___x_29_; 
v___x_29_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__4, &lp_PrnCore_priorA___lam__0___closed__4_once, _init_lp_PrnCore_priorA___lam__0___closed__4);
return v___x_29_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_priorA___lam__0___boxed(lean_object* v___x_30_, lean_object* v_v_31_){
_start:
{
lean_object* v_res_32_; 
v_res_32_ = lp_PrnCore_priorA___lam__0(v___x_30_, v_v_31_);
lean_dec(v_v_31_);
return v_res_32_;
}
}
static lean_object* _init_lp_PrnCore_cptB___lam__0___closed__0(void){
_start:
{
lean_object* v___x_42_; lean_object* v___x_43_; 
v___x_42_ = lean_unsigned_to_nat(4u);
v___x_43_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_42_);
return v___x_43_;
}
}
static lean_object* _init_lp_PrnCore_cptB___lam__0___closed__1(void){
_start:
{
lean_object* v___x_44_; lean_object* v___x_45_; lean_object* v___x_46_; 
v___x_44_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__1, &lp_PrnCore_priorA___lam__0___closed__1_once, _init_lp_PrnCore_priorA___lam__0___closed__1);
v___x_45_ = lean_obj_once(&lp_PrnCore_cptB___lam__0___closed__0, &lp_PrnCore_cptB___lam__0___closed__0_once, _init_lp_PrnCore_cptB___lam__0___closed__0);
v___x_46_ = l_Rat_div(v___x_45_, v___x_44_);
return v___x_46_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_cptB___lam__0(lean_object* v___x_47_, lean_object* v___x_48_, lean_object* v_v_49_){
_start:
{
lean_object* v___x_50_; uint8_t v___x_51_; 
lean_inc(v___x_47_);
v___x_50_ = l_List_getD___redArg(v_v_49_, v___x_47_, v___x_47_);
v___x_51_ = lean_nat_dec_eq(v___x_50_, v___x_48_);
lean_dec(v___x_50_);
if (v___x_51_ == 0)
{
lean_object* v___x_52_; uint8_t v___x_53_; 
lean_inc(v___x_48_);
v___x_52_ = l_List_getD___redArg(v_v_49_, v___x_48_, v___x_47_);
lean_dec(v___x_47_);
v___x_53_ = lean_nat_dec_eq(v___x_52_, v___x_48_);
lean_dec(v___x_52_);
if (v___x_53_ == 0)
{
lean_object* v___x_54_; 
lean_dec(v___x_48_);
v___x_54_ = lean_obj_once(&lp_PrnCore_cptB___lam__0___closed__1, &lp_PrnCore_cptB___lam__0___closed__1_once, _init_lp_PrnCore_cptB___lam__0___closed__1);
return v___x_54_;
}
else
{
lean_object* v___x_55_; lean_object* v___x_56_; lean_object* v___x_57_; 
v___x_55_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_48_);
v___x_56_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__1, &lp_PrnCore_priorA___lam__0___closed__1_once, _init_lp_PrnCore_priorA___lam__0___closed__1);
v___x_57_ = l_Rat_div(v___x_55_, v___x_56_);
lean_dec_ref(v___x_55_);
return v___x_57_;
}
}
else
{
lean_object* v___x_58_; uint8_t v___x_59_; 
lean_inc(v___x_48_);
v___x_58_ = l_List_getD___redArg(v_v_49_, v___x_48_, v___x_47_);
lean_dec(v___x_47_);
v___x_59_ = lean_nat_dec_eq(v___x_58_, v___x_48_);
lean_dec(v___x_58_);
if (v___x_59_ == 0)
{
lean_object* v___x_60_; lean_object* v___x_61_; lean_object* v___x_62_; 
v___x_60_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_48_);
v___x_61_ = lean_obj_once(&lp_PrnCore_priorA___lam__0___closed__1, &lp_PrnCore_priorA___lam__0___closed__1_once, _init_lp_PrnCore_priorA___lam__0___closed__1);
v___x_62_ = l_Rat_div(v___x_60_, v___x_61_);
lean_dec_ref(v___x_60_);
return v___x_62_;
}
else
{
lean_object* v___x_63_; 
lean_dec(v___x_48_);
v___x_63_ = lean_obj_once(&lp_PrnCore_cptB___lam__0___closed__1, &lp_PrnCore_cptB___lam__0___closed__1_once, _init_lp_PrnCore_cptB___lam__0___closed__1);
return v___x_63_;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_cptB___lam__0___boxed(lean_object* v___x_64_, lean_object* v___x_65_, lean_object* v_v_66_){
_start:
{
lean_object* v_res_67_; 
v_res_67_ = lp_PrnCore_cptB___lam__0(v___x_64_, v___x_65_, v_v_66_);
lean_dec(v_v_66_);
return v_res_67_;
}
}
static lean_object* _init_lp_PrnCore_cptC___lam__0___closed__0(void){
_start:
{
lean_object* v___x_81_; lean_object* v___x_82_; 
v___x_81_ = lean_unsigned_to_nat(9u);
v___x_82_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_81_);
return v___x_82_;
}
}
static lean_object* _init_lp_PrnCore_cptC___lam__0___closed__1(void){
_start:
{
lean_object* v___x_83_; lean_object* v___x_84_; 
v___x_83_ = lean_unsigned_to_nat(10u);
v___x_84_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_83_);
return v___x_84_;
}
}
static lean_object* _init_lp_PrnCore_cptC___lam__0___closed__2(void){
_start:
{
lean_object* v___x_85_; lean_object* v___x_86_; lean_object* v___x_87_; 
v___x_85_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__1, &lp_PrnCore_cptC___lam__0___closed__1_once, _init_lp_PrnCore_cptC___lam__0___closed__1);
v___x_86_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__0, &lp_PrnCore_cptC___lam__0___closed__0_once, _init_lp_PrnCore_cptC___lam__0___closed__0);
v___x_87_ = l_Rat_div(v___x_86_, v___x_85_);
return v___x_87_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_cptC___lam__0(lean_object* v___x_88_, lean_object* v_v_89_){
_start:
{
lean_object* v___x_90_; lean_object* v___x_91_; uint8_t v___x_92_; 
v___x_90_ = lean_unsigned_to_nat(0u);
v___x_91_ = l_List_getD___redArg(v_v_89_, v___x_90_, v___x_90_);
v___x_92_ = lean_nat_dec_eq(v___x_91_, v___x_88_);
lean_dec(v___x_91_);
if (v___x_92_ == 0)
{
lean_object* v___x_93_; uint8_t v___x_94_; 
lean_inc(v___x_88_);
v___x_93_ = l_List_getD___redArg(v_v_89_, v___x_88_, v___x_90_);
v___x_94_ = lean_nat_dec_eq(v___x_93_, v___x_88_);
lean_dec(v___x_93_);
if (v___x_94_ == 0)
{
lean_object* v___x_95_; 
lean_dec(v___x_88_);
v___x_95_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__2, &lp_PrnCore_cptC___lam__0___closed__2_once, _init_lp_PrnCore_cptC___lam__0___closed__2);
return v___x_95_;
}
else
{
lean_object* v___x_96_; lean_object* v___x_97_; lean_object* v___x_98_; 
v___x_96_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_88_);
v___x_97_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__1, &lp_PrnCore_cptC___lam__0___closed__1_once, _init_lp_PrnCore_cptC___lam__0___closed__1);
v___x_98_ = l_Rat_div(v___x_96_, v___x_97_);
lean_dec_ref(v___x_96_);
return v___x_98_;
}
}
else
{
lean_object* v___x_99_; uint8_t v___x_100_; 
lean_inc(v___x_88_);
v___x_99_ = l_List_getD___redArg(v_v_89_, v___x_88_, v___x_90_);
v___x_100_ = lean_nat_dec_eq(v___x_99_, v___x_88_);
lean_dec(v___x_99_);
if (v___x_100_ == 0)
{
lean_object* v___x_101_; lean_object* v___x_102_; lean_object* v___x_103_; 
v___x_101_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_88_);
v___x_102_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__1, &lp_PrnCore_cptC___lam__0___closed__1_once, _init_lp_PrnCore_cptC___lam__0___closed__1);
v___x_103_ = l_Rat_div(v___x_101_, v___x_102_);
lean_dec_ref(v___x_101_);
return v___x_103_;
}
else
{
lean_object* v___x_104_; 
lean_dec(v___x_88_);
v___x_104_ = lean_obj_once(&lp_PrnCore_cptC___lam__0___closed__2, &lp_PrnCore_cptC___lam__0___closed__2_once, _init_lp_PrnCore_cptC___lam__0___closed__2);
return v___x_104_;
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_cptC___lam__0___boxed(lean_object* v___x_105_, lean_object* v_v_106_){
_start:
{
lean_object* v_res_107_; 
v_res_107_ = lp_PrnCore_cptC___lam__0(v___x_105_, v_v_106_);
lean_dec(v_v_106_);
return v_res_107_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1(lean_object* v_as_130_, size_t v_i_131_, size_t v_stop_132_, lean_object* v_b_133_){
_start:
{
uint8_t v___x_134_; 
v___x_134_ = lean_usize_dec_eq(v_i_131_, v_stop_132_);
if (v___x_134_ == 0)
{
size_t v___x_135_; size_t v___x_136_; lean_object* v___x_137_; lean_object* v___x_138_; 
v___x_135_ = ((size_t)1ULL);
v___x_136_ = lean_usize_sub(v_i_131_, v___x_135_);
v___x_137_ = lean_array_uget_borrowed(v_as_130_, v___x_136_);
v___x_138_ = l_Rat_mul(v___x_137_, v_b_133_);
v_i_131_ = v___x_136_;
v_b_133_ = v___x_138_;
goto _start;
}
else
{
return v_b_133_;
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1___boxed(lean_object* v_as_140_, lean_object* v_i_141_, lean_object* v_stop_142_, lean_object* v_b_143_){
_start:
{
size_t v_i_boxed_144_; size_t v_stop_boxed_145_; lean_object* v_res_146_; 
v_i_boxed_144_ = lean_unbox_usize(v_i_141_);
lean_dec(v_i_141_);
v_stop_boxed_145_ = lean_unbox_usize(v_stop_142_);
lean_dec(v_stop_142_);
v_res_146_ = lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1(v_as_140_, v_i_boxed_144_, v_stop_boxed_145_, v_b_143_);
lean_dec_ref(v_as_140_);
return v_res_146_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0(lean_object* v_init_147_, lean_object* v_l_148_){
_start:
{
lean_object* v___x_149_; lean_object* v___x_150_; lean_object* v___x_151_; uint8_t v___x_152_; 
v___x_149_ = lean_array_mk(v_l_148_);
v___x_150_ = lean_array_get_size(v___x_149_);
v___x_151_ = lean_unsigned_to_nat(0u);
v___x_152_ = lean_nat_dec_lt(v___x_151_, v___x_150_);
if (v___x_152_ == 0)
{
lean_dec_ref(v___x_149_);
return v_init_147_;
}
else
{
size_t v___x_153_; size_t v___x_154_; lean_object* v___x_155_; 
v___x_153_ = lean_usize_of_nat(v___x_150_);
v___x_154_ = ((size_t)0ULL);
v___x_155_ = lp_PrnCore___private_Init_Data_Array_Basic_0__Array_foldrMUnsafe_fold___at___00List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0_spec__1(v___x_149_, v___x_153_, v___x_154_, v_init_147_);
lean_dec_ref(v___x_149_);
return v___x_155_;
}
}
}
static lean_object* _init_lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0(void){
_start:
{
lean_object* v___x_156_; lean_object* v___x_157_; 
v___x_156_ = lean_unsigned_to_nat(1u);
v___x_157_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_156_);
return v___x_157_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_prodTR___at___00jointProduct_spec__0(lean_object* v_l_158_){
_start:
{
lean_object* v___x_159_; lean_object* v___x_160_; 
v___x_159_ = lean_obj_once(&lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0, &lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0_once, _init_lp_PrnCore_List_prodTR___at___00jointProduct_spec__0___closed__0);
v___x_160_ = lp_PrnCore_List_foldrTR___at___00List_prodTR___at___00jointProduct_spec__0_spec__0(v___x_159_, v_l_158_);
return v___x_160_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_jointProduct(lean_object* v_g_161_, lean_object* v_a_162_){
_start:
{
lean_object* v_factors_163_; lean_object* v___x_164_; lean_object* v___x_165_; lean_object* v___x_166_; 
v_factors_163_ = lean_ctor_get(v_g_161_, 1);
lean_inc(v_factors_163_);
lean_dec_ref(v_g_161_);
v___x_164_ = lean_box(0);
v___x_165_ = lp_PrnCore_List_mapTR_loop___at___00jointWeight_spec__0(v_a_162_, v_factors_163_, v___x_164_);
v___x_166_ = lp_PrnCore_List_prodTR___at___00jointProduct_spec__0(v___x_165_);
return v___x_166_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_jointProduct___boxed(lean_object* v_g_167_, lean_object* v_a_168_){
_start:
{
lean_object* v_res_169_; 
v_res_169_ = lp_PrnCore_jointProduct(v_g_167_, v_a_168_);
lean_dec(v_a_168_);
return v_res_169_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00partitionProduct_spec__0(lean_object* v_g_170_, lean_object* v_a_171_, lean_object* v_a_172_){
_start:
{
if (lean_obj_tag(v_a_171_) == 0)
{
lean_object* v___x_173_; 
lean_dec_ref(v_g_170_);
v___x_173_ = l_List_reverse___redArg(v_a_172_);
return v___x_173_;
}
else
{
lean_object* v_head_174_; lean_object* v_tail_175_; lean_object* v___x_177_; uint8_t v_isShared_178_; uint8_t v_isSharedCheck_184_; 
v_head_174_ = lean_ctor_get(v_a_171_, 0);
v_tail_175_ = lean_ctor_get(v_a_171_, 1);
v_isSharedCheck_184_ = !lean_is_exclusive(v_a_171_);
if (v_isSharedCheck_184_ == 0)
{
v___x_177_ = v_a_171_;
v_isShared_178_ = v_isSharedCheck_184_;
goto v_resetjp_176_;
}
else
{
lean_inc(v_tail_175_);
lean_inc(v_head_174_);
lean_dec(v_a_171_);
v___x_177_ = lean_box(0);
v_isShared_178_ = v_isSharedCheck_184_;
goto v_resetjp_176_;
}
v_resetjp_176_:
{
lean_object* v___x_179_; lean_object* v___x_181_; 
lean_inc_ref(v_g_170_);
v___x_179_ = lp_PrnCore_jointProduct(v_g_170_, v_head_174_);
lean_dec(v_head_174_);
if (v_isShared_178_ == 0)
{
lean_ctor_set(v___x_177_, 1, v_a_172_);
lean_ctor_set(v___x_177_, 0, v___x_179_);
v___x_181_ = v___x_177_;
goto v_reusejp_180_;
}
else
{
lean_object* v_reuseFailAlloc_183_; 
v_reuseFailAlloc_183_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_183_, 0, v___x_179_);
lean_ctor_set(v_reuseFailAlloc_183_, 1, v_a_172_);
v___x_181_ = v_reuseFailAlloc_183_;
goto v_reusejp_180_;
}
v_reusejp_180_:
{
v_a_171_ = v_tail_175_;
v_a_172_ = v___x_181_;
goto _start;
}
}
}
}
}
LEAN_EXPORT lean_object* lp_PrnCore_partitionProduct(lean_object* v_g_185_){
_start:
{
lean_object* v___x_186_; lean_object* v___x_187_; lean_object* v___x_188_; lean_object* v___x_189_; 
lean_inc_ref(v_g_185_);
v___x_186_ = lp_PrnCore_allAssignments(v_g_185_);
v___x_187_ = lean_box(0);
v___x_188_ = lp_PrnCore_List_mapTR_loop___at___00partitionProduct_spec__0(v_g_185_, v___x_186_, v___x_187_);
v___x_189_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_188_);
return v___x_189_;
}
}
static lean_object* _init_lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0(void){
_start:
{
lean_object* v___x_190_; lean_object* v___x_191_; 
v___x_190_ = lean_unsigned_to_nat(0u);
v___x_191_ = l_Nat_cast___at___00Dyadic_toRat_spec__0(v___x_190_);
return v___x_191_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0(lean_object* v_a_192_, lean_object* v_a_193_){
_start:
{
if (lean_obj_tag(v_a_192_) == 0)
{
lean_object* v___x_194_; 
v___x_194_ = l_List_reverse___redArg(v_a_193_);
return v___x_194_;
}
else
{
lean_object* v_head_195_; lean_object* v_tail_196_; lean_object* v___x_198_; uint8_t v_isShared_199_; uint8_t v_isSharedCheck_214_; 
v_head_195_ = lean_ctor_get(v_a_192_, 0);
v_tail_196_ = lean_ctor_get(v_a_192_, 1);
v_isSharedCheck_214_ = !lean_is_exclusive(v_a_192_);
if (v_isSharedCheck_214_ == 0)
{
v___x_198_ = v_a_192_;
v_isShared_199_ = v_isSharedCheck_214_;
goto v_resetjp_197_;
}
else
{
lean_inc(v_tail_196_);
lean_inc(v_head_195_);
lean_dec(v_a_192_);
v___x_198_ = lean_box(0);
v_isShared_199_ = v_isSharedCheck_214_;
goto v_resetjp_197_;
}
v_resetjp_197_:
{
lean_object* v___y_201_; lean_object* v___x_206_; lean_object* v___x_207_; lean_object* v___x_208_; lean_object* v___x_209_; uint8_t v___x_210_; 
v___x_206_ = lean_unsigned_to_nat(0u);
v___x_207_ = lean_unsigned_to_nat(2u);
v___x_208_ = l_List_getD___redArg(v_head_195_, v___x_207_, v___x_206_);
v___x_209_ = lean_unsigned_to_nat(1u);
v___x_210_ = lean_nat_dec_eq(v___x_208_, v___x_209_);
lean_dec(v___x_208_);
if (v___x_210_ == 0)
{
lean_object* v___x_211_; 
lean_dec(v_head_195_);
v___x_211_ = lean_obj_once(&lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0, &lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0_once, _init_lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0);
v___y_201_ = v___x_211_;
goto v___jp_200_;
}
else
{
lean_object* v___x_212_; lean_object* v___x_213_; 
v___x_212_ = ((lean_object*)(lp_PrnCore_chainGraph));
v___x_213_ = lp_PrnCore_jointProduct(v___x_212_, v_head_195_);
lean_dec(v_head_195_);
v___y_201_ = v___x_213_;
goto v___jp_200_;
}
v___jp_200_:
{
lean_object* v___x_203_; 
if (v_isShared_199_ == 0)
{
lean_ctor_set(v___x_198_, 1, v_a_193_);
lean_ctor_set(v___x_198_, 0, v___y_201_);
v___x_203_ = v___x_198_;
goto v_reusejp_202_;
}
else
{
lean_object* v_reuseFailAlloc_205_; 
v_reuseFailAlloc_205_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_205_, 0, v___y_201_);
lean_ctor_set(v_reuseFailAlloc_205_, 1, v_a_193_);
v___x_203_ = v_reuseFailAlloc_205_;
goto v_reusejp_202_;
}
v_reusejp_202_:
{
v_a_192_ = v_tail_196_;
v_a_193_ = v___x_203_;
goto _start;
}
}
}
}
}
}
static lean_object* _init_lp_PrnCore_marginalCOne___closed__0(void){
_start:
{
lean_object* v___x_215_; lean_object* v___x_216_; 
v___x_215_ = ((lean_object*)(lp_PrnCore_kDomains));
v___x_216_ = lp_PrnCore_assignments(v___x_215_);
return v___x_216_;
}
}
static lean_object* _init_lp_PrnCore_marginalCOne___closed__1(void){
_start:
{
lean_object* v___x_217_; lean_object* v___x_218_; lean_object* v___x_219_; 
v___x_217_ = lean_box(0);
v___x_218_ = lean_obj_once(&lp_PrnCore_marginalCOne___closed__0, &lp_PrnCore_marginalCOne___closed__0_once, _init_lp_PrnCore_marginalCOne___closed__0);
v___x_219_ = lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0(v___x_218_, v___x_217_);
return v___x_219_;
}
}
static lean_object* _init_lp_PrnCore_marginalCOne___closed__2(void){
_start:
{
lean_object* v___x_220_; lean_object* v___x_221_; 
v___x_220_ = lean_obj_once(&lp_PrnCore_marginalCOne___closed__1, &lp_PrnCore_marginalCOne___closed__1_once, _init_lp_PrnCore_marginalCOne___closed__1);
v___x_221_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_220_);
return v___x_221_;
}
}
static lean_object* _init_lp_PrnCore_marginalCOne(void){
_start:
{
lean_object* v___x_222_; 
v___x_222_ = lean_obj_once(&lp_PrnCore_marginalCOne___closed__2, &lp_PrnCore_marginalCOne___closed__2_once, _init_lp_PrnCore_marginalCOne___closed__2);
return v___x_222_;
}
}
LEAN_EXPORT lean_object* lp_PrnCore_List_mapTR_loop___at___00jointAOneCOne_spec__0(lean_object* v_a_223_, lean_object* v_a_224_){
_start:
{
if (lean_obj_tag(v_a_223_) == 0)
{
lean_object* v___x_225_; 
v___x_225_ = l_List_reverse___redArg(v_a_224_);
return v___x_225_;
}
else
{
lean_object* v_head_226_; lean_object* v_tail_227_; lean_object* v___x_229_; uint8_t v_isShared_230_; uint8_t v_isSharedCheck_248_; 
v_head_226_ = lean_ctor_get(v_a_223_, 0);
v_tail_227_ = lean_ctor_get(v_a_223_, 1);
v_isSharedCheck_248_ = !lean_is_exclusive(v_a_223_);
if (v_isSharedCheck_248_ == 0)
{
v___x_229_ = v_a_223_;
v_isShared_230_ = v_isSharedCheck_248_;
goto v_resetjp_228_;
}
else
{
lean_inc(v_tail_227_);
lean_inc(v_head_226_);
lean_dec(v_a_223_);
v___x_229_ = lean_box(0);
v_isShared_230_ = v_isSharedCheck_248_;
goto v_resetjp_228_;
}
v_resetjp_228_:
{
lean_object* v___y_232_; lean_object* v___x_237_; lean_object* v___x_238_; lean_object* v___x_239_; uint8_t v___x_240_; 
v___x_237_ = lean_unsigned_to_nat(0u);
v___x_238_ = l_List_getD___redArg(v_head_226_, v___x_237_, v___x_237_);
v___x_239_ = lean_unsigned_to_nat(1u);
v___x_240_ = lean_nat_dec_eq(v___x_238_, v___x_239_);
lean_dec(v___x_238_);
if (v___x_240_ == 0)
{
lean_object* v___x_241_; 
lean_dec(v_head_226_);
v___x_241_ = lean_obj_once(&lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0, &lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0_once, _init_lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0);
v___y_232_ = v___x_241_;
goto v___jp_231_;
}
else
{
lean_object* v___x_242_; lean_object* v___x_243_; uint8_t v___x_244_; 
v___x_242_ = lean_unsigned_to_nat(2u);
v___x_243_ = l_List_getD___redArg(v_head_226_, v___x_242_, v___x_237_);
v___x_244_ = lean_nat_dec_eq(v___x_243_, v___x_239_);
lean_dec(v___x_243_);
if (v___x_244_ == 0)
{
lean_object* v___x_245_; 
lean_dec(v_head_226_);
v___x_245_ = lean_obj_once(&lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0, &lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0_once, _init_lp_PrnCore_List_mapTR_loop___at___00marginalCOne_spec__0___closed__0);
v___y_232_ = v___x_245_;
goto v___jp_231_;
}
else
{
lean_object* v___x_246_; lean_object* v___x_247_; 
v___x_246_ = ((lean_object*)(lp_PrnCore_chainGraph));
v___x_247_ = lp_PrnCore_jointProduct(v___x_246_, v_head_226_);
lean_dec(v_head_226_);
v___y_232_ = v___x_247_;
goto v___jp_231_;
}
}
v___jp_231_:
{
lean_object* v___x_234_; 
if (v_isShared_230_ == 0)
{
lean_ctor_set(v___x_229_, 1, v_a_224_);
lean_ctor_set(v___x_229_, 0, v___y_232_);
v___x_234_ = v___x_229_;
goto v_reusejp_233_;
}
else
{
lean_object* v_reuseFailAlloc_236_; 
v_reuseFailAlloc_236_ = lean_alloc_ctor(1, 2, 0);
lean_ctor_set(v_reuseFailAlloc_236_, 0, v___y_232_);
lean_ctor_set(v_reuseFailAlloc_236_, 1, v_a_224_);
v___x_234_ = v_reuseFailAlloc_236_;
goto v_reusejp_233_;
}
v_reusejp_233_:
{
v_a_223_ = v_tail_227_;
v_a_224_ = v___x_234_;
goto _start;
}
}
}
}
}
}
static lean_object* _init_lp_PrnCore_jointAOneCOne___closed__0(void){
_start:
{
lean_object* v___x_249_; lean_object* v___x_250_; lean_object* v___x_251_; 
v___x_249_ = lean_box(0);
v___x_250_ = lean_obj_once(&lp_PrnCore_marginalCOne___closed__0, &lp_PrnCore_marginalCOne___closed__0_once, _init_lp_PrnCore_marginalCOne___closed__0);
v___x_251_ = lp_PrnCore_List_mapTR_loop___at___00jointAOneCOne_spec__0(v___x_250_, v___x_249_);
return v___x_251_;
}
}
static lean_object* _init_lp_PrnCore_jointAOneCOne___closed__1(void){
_start:
{
lean_object* v___x_252_; lean_object* v___x_253_; 
v___x_252_ = lean_obj_once(&lp_PrnCore_jointAOneCOne___closed__0, &lp_PrnCore_jointAOneCOne___closed__0_once, _init_lp_PrnCore_jointAOneCOne___closed__0);
v___x_253_ = lp_PrnCore_List_sumTR___at___00jointWeight_spec__1(v___x_252_);
return v___x_253_;
}
}
static lean_object* _init_lp_PrnCore_jointAOneCOne(void){
_start:
{
lean_object* v___x_254_; 
v___x_254_ = lean_obj_once(&lp_PrnCore_jointAOneCOne___closed__1, &lp_PrnCore_jointAOneCOne___closed__1_once, _init_lp_PrnCore_jointAOneCOne___closed__1);
return v___x_254_;
}
}
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore_Regression(uint8_t builtin) {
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
lp_PrnCore_marginalCOne = _init_lp_PrnCore_marginalCOne();
lean_mark_persistent(lp_PrnCore_marginalCOne);
lp_PrnCore_jointAOneCOne = _init_lp_PrnCore_jointAOneCOne();
lean_mark_persistent(lp_PrnCore_jointAOneCOne);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
