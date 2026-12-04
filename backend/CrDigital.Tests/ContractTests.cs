using CrDigital.Api;
using Xunit;
using System.Text.Json.Nodes;
namespace CrDigital.Tests;
public class ContractTests {
    [Theory]
    [InlineData(" n1 ","N1")][InlineData("n5","N5")][InlineData("",null)]
    public void NivelValido(string input,string? expected)=>Assert.Equal(expected,Contract.Nivel(input,"nivel"));
    [Theory][InlineData("N0")][InlineData("N6")][InlineData("abc")]
    public void NivelInvalido(string input)=>Assert.Equal(400,Assert.Throws<ContractException>(()=>Contract.Nivel(input,"nivel")).Status);
    [Theory][InlineData("A","A")][InlineData(" tarde ","B")][InlineData("NOITE","C")][InlineData("ignorado",null)]
    public void Turno(string input,string? expected)=>Assert.Equal(expected,Contract.Turno(input));
    [Theory][InlineData("true",true)][InlineData("SIM",true)][InlineData("0",false)][InlineData("nao",false)][InlineData("outro",null)]
    public void Top3(string input,bool? expected)=>Assert.Equal(expected,Contract.Top3(input));
    [Theory][InlineData("1",1)][InlineData("30",30)][InlineData("31",10)][InlineData("abc",10)][InlineData(null,10)]
    public void LimiteSnapshots(string? input,int expected)=>Assert.Equal(expected,Contract.Snapshots(input));
    [Theory][InlineData("1",1d)][InlineData("8.5",8.5d)][InlineData("8,5",85d)][InlineData(" ",null)][InlineData("abc",null)]
    public void OverrideLegado(string input,double? expected)=>Assert.Equal(expected,Contract.Numero(input));
    [Theory][InlineData("OEE",90,85,75,false,"VERDE")][InlineData("OEE",80,85,75,false,"AMARELO")][InlineData("OEE",70,85,75,false,"VERMELHO")]
    [InlineData("OEE",80,85,75,true,"VERDE")][InlineData("Delay",5,5,8,false,"VERDE")][InlineData("Delay",8,5,8,false,"AMARELO")][InlineData("Delay",9,5,8,true,"VERMELHO")]
    public void Semaforo(string nome,double v,double verde,double amarelo,bool resumo,string expected)=>Assert.Equal(expected,Contract.Semaforo(nome,v,verde,amarelo,resumo));
    [Theory][InlineData("abc")][InlineData("-1")][InlineData("")]
    public void IdInvalido(string v)=>Assert.Equal(400,Assert.Throws<ContractException>(()=>Contract.Id(v,"ID inválido")).Status);
    [Fact] public void IdValido()=>Assert.Equal(1L,Contract.Id(" 001 ","ID inválido"));
    [Fact] public void StatusValido()=>Assert.Equal("EM_TRATATIVA",Contract.Status(" em_tratativa "));
    [Fact] public void StatusInvalido()=>Assert.Equal(400,Assert.Throws<ContractException>(()=>Contract.Status("em tratativa")).Status);
    [Theory][InlineData("{\"tendencia\":\"QUEDA\"}","QUEDA")][InlineData("{\"trend\":\"MELHORA\"}","MELHORA")][InlineData("{}","ESTAVEL")][InlineData("{\"tendencia\":10}","MELHORA")]
    public void Tendencia(string json,string expected)=>Assert.Equal(expected,Contract.Tendencia(JsonNode.Parse(json),90,80));
}
