// Lean compiler output
// Module: PrnCore
// Imports: public import Init public meta import Init public import PrnCore.Basic public import PrnCore.Probability.Distribution public import PrnCore.Probability.KL public import PrnCore.Graph.Scope public import PrnCore.Graph.FactorGraph public import PrnCore.Energy.Energy public import PrnCore.Energy.Partition public import PrnCore.Inference.SumProduct public import PrnCore.Inference.BeliefPropagation public import PrnCore.Bayesian.Prior public import PrnCore.Bayesian.Posterior public import PrnCore.Regression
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
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_Init(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Basic(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Probability_Distribution(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Probability_KL(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Graph_Scope(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Graph_FactorGraph(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Energy_Energy(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Energy_Partition(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Inference_SumProduct(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Inference_BeliefPropagation(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Bayesian_Prior(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Bayesian_Posterior(uint8_t builtin);
lean_object* initialize_PrnCore_PrnCore_Regression(uint8_t builtin);
void lean_initialize_runtime_module();
static bool _G_initialized = false;
LEAN_EXPORT lean_object* initialize_PrnCore_PrnCore(uint8_t builtin) {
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
res = initialize_PrnCore_PrnCore_Probability_Distribution(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Probability_KL(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Graph_Scope(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Graph_FactorGraph(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Energy_Energy(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Energy_Partition(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Inference_SumProduct(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Inference_BeliefPropagation(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Bayesian_Prior(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Bayesian_Posterior(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
res = initialize_PrnCore_PrnCore_Regression(builtin);
if (lean_io_result_is_error(res)) return res;
lean_dec_ref(res);
return lean_io_result_mk_ok(lean_box(0));
}
#ifdef __cplusplus
}
#endif
