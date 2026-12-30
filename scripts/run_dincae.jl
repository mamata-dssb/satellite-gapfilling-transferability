# Run DINCAE on a German Bight file prepared by scripts/prepare_dincae.py.
#
#   julia scripts/run_dincae.jl data/dincae/dincae_CHL.nc 50
#
# The second argument is the number of epochs. Start with a small number to
# confirm the whole thing runs before committing to a long training run.
#
# Hyperparameters below are the published ones from Supplement Table S2 of
# Mehdipour et al. 2026, so this is their configuration on our region rather
# than settings we invented. Three published values have no matching argument
# in DINCAE.reconstruct and are therefore not set here: jitter_std 0.035,
# laplacian_penalty false, and the exact skip-connection arrangement.
#
# NOT TESTED. Written against the DINCAE.jl documentation without access to a
# GPU or a Julia install. Report the first error rather than working around it.

using DINCAE
using CUDA

if length(ARGS) < 1
    error("usage: julia scripts/run_dincae.jl <prepared.nc> [epochs]")
end

filename = ARGS[1]
epochs = length(ARGS) >= 2 ? parse(Int, ARGS[2]) : 50
varname = "CHL"

isfile(filename) || error("file not found: $filename")

if !CUDA.functional()
    error("CUDA is not functional, refusing to run on CPU; it would take days")
end

Atype = CuArray{Float32}
@info "device" CUDA.name(CUDA.device()) epochs filename

mkpath("results/dincae")
outfile = "results/dincae/dincae_$(varname)_$(epochs)epochs.nc"

# data_all[1] trains the network, data_all[2:end] are reconstructed with it.
# Reconstructing the same record it trained on needs the entry twice.
data = [(filename = filename, varname = varname, isoutput = true)]
data_all = [data, data]
fnames_rec = [outfile]

elapsed = @elapsed DINCAE.reconstruct(
    Atype, data_all, fnames_rec;
    epochs = epochs,
    batch_size = 29,
    learning_rate = 1.49e-4,
    enc_nfilter_internal = [60, 98, 159, 258],
    ntime_win = 3,
    upsampling_method = :nearest,
    regularization_L2_beta = 9.2e-4,
    loss_weights_refine = (0.32, 0.68),
    save_epochs = [epochs],
)

@info "done" outfile elapsed_seconds = round(elapsed, digits = 1)
println()
println("Report back: the elapsed seconds above, peak GPU memory from")
println("nvidia-smi during the run, and whether $outfile was written.")
