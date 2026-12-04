using CrDigital.Api;
using Npgsql;
using System.Text.Json.Nodes;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddOpenApi();
// Evita logs de sucesso por requisição; falhas continuam registradas.
builder.Logging.AddFilter("Microsoft.AspNetCore", LogLevel.Warning);
builder.Services.AddSingleton(_ => {
    var cs = new NpgsqlConnectionStringBuilder {
        Host = Environment.GetEnvironmentVariable("PGR_DB_HOST") ?? "localhost",
        Port = int.Parse(Environment.GetEnvironmentVariable("PGR_DB_PORT") ?? "55432"),
        Database = Environment.GetEnvironmentVariable("PGR_DB_NAME") ?? "pgr_teste",
        Username = Environment.GetEnvironmentVariable("PGR_DB_USER") ?? "pgr_dev",
        Password = Environment.GetEnvironmentVariable("PGR_DB_PASSWORD") ?? "pgr_dev_password",
        Pooling = true, Timeout = 10, CommandTimeout = 30
    };
    return NpgsqlDataSource.Create(cs.ConnectionString);
});
builder.Services.AddSingleton<QueryCounter>();
builder.Services.AddScoped<Database>();
builder.Services.AddScoped<Rotinas>();
var app = builder.Build();
app.MapOpenApi();
app.Use(async (ctx, next) => {
    try {
        if (!HttpMethods.IsGet(ctx.Request.Method)) {
            ctx.Response.StatusCode=405;
            await ctx.Response.WriteAsJsonAsync(new { erro="Método não permitido", metodo_recebido=ctx.Request.Method.ToUpperInvariant() });
            return;
        }
        await next();
        if (ctx.Response.StatusCode==404 && !ctx.Response.HasStarted)
            await ctx.Response.WriteAsJsonAsync(new { erro="Rota não encontrada", caminho=ctx.Request.Path.Value });
    } catch (ContractException e) {
        ctx.Response.StatusCode=e.Status;
        await ctx.Response.WriteAsJsonAsync(e.Body);
    } catch (Exception e) {
        app.Logger.LogError(e,"Falha em {Path}",ctx.Request.Path);
        ctx.Response.StatusCode=500;
        await ctx.Response.WriteAsJsonAsync(new { erro="Erro interno" });
    }
});
app.MapGet("/health", async (Database db) => {
    try {
        await db.Read("SELECT to_jsonb(1)");
        return Results.Json(new {status="ok",servico="cr-digital-legado",banco="postgres",ultimaRequisicaoEm=DateTime.UtcNow.ToString("O"),consultasAcumuladas=db.Total});
    } catch {
        return Results.Json(new {status="erro",servico="cr-digital-legado",banco="offline",detalhe="Falha ao verificar banco"},statusCode:500);
    }
}).Produces<HealthResponse>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Health").WithSummary("Disponibilidade do serviço e PostgreSQL");
app.MapGet("/api/reunioes", async (Rotinas r,string? plantaId,string? nivel,string? turno) => Results.Json(await r.Reunioes(plantaId,nivel,turno))).Produces<ListResponse<ReuniaoItem>>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Reunioes").WithSummary("Lista reuniões (até 12)");
app.MapGet("/api/dashboard/{plantaId}", async (Rotinas r,string plantaId,string? dias) => Results.Json(await r.Dashboard(plantaId,dias))).Produces<DashboardResponse>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Dashboard").WithSummary("Snapshots e indicadores da planta (dias: limite 1–30)");
app.MapGet("/api/piaps", async (Rotinas r,string? status,string? top3) => Results.Json(await r.Piaps(status,top3))).Produces<ListResponse<PiapItem>>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Piaps").WithSummary("Anomalias, escalonamentos e comentários");
app.MapGet("/api/escalonamentos", async (Rotinas r,string? nivelOrigem,string? nivelDestino) => Results.Json(await r.Escalonamentos(nivelOrigem,nivelDestino))).Produces<ListResponse<EscalamentoItem>>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Escalonamentos").WithSummary("Trilha de escalonamento");
app.MapGet("/api/reunioes/{id}/resumo", async (Rotinas r,string id) => Results.Json(await r.Resumo(id))).Produces<ResumoResponse>().Produces<ErrorResponse>(400).Produces<ErrorResponse>(404).Produces<ErrorResponse>(500).WithName("Resumo").WithSummary("Documento completo da reunião");
app.Run();
