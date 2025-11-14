#!/usr/bin/env python3.11
"""
Script para extrair lista completa de Matérias e Assuntos do TEC Concursos
VERSÃO ROBUSTA - Navegação mais confiável com múltiplas estratégias

Correção: Usa múltiplos métodos para clicar em "Próxima" e verifica mudança de página
"""

from playwright.sync_api import sync_playwright
import json
import time
import math
from datetime import datetime
from pathlib import Path

def fazer_login_manual(page, email=None, senha=None):
    """Login manual usando page.pause()"""
    print("\n" + "=" * 80)
    print("🔐 LOGIN")
    print("=" * 80)
    
    try:
        print("\n[1/4] Navegando...")
        page.goto("https://www.tecconcursos.com.br/login")
        page.wait_for_load_state("domcontentloaded")
        
        if email and senha:
            print("\n[2/4] Preenchendo credenciais...")
            page.get_by_role("textbox", name="Endereço de e-mail").fill(email)
            page.get_by_role("textbox", name="Senha de acesso").fill(senha)
        
        print("\n[3/4] AÇÃO MANUAL:")
        print("  👉 Resolva CAPTCHA e clique 'Entrar'")
        print("  👉 FECHE o Inspector")
        
        page.pause()
        
        print("\n[4/4] ✅ Login OK!")
        return True
        
    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        return False


def clicar_proxima_pagina(page, pagina_alvo):
    """
    Tenta múltiplas estratégias para navegar para próxima página
    """
    # Aguardar um pouco antes de tentar
    time.sleep(2)
    
    # Estratégia 1: Tentar clicar no número da página diretamente
    try:
        page.get_by_text(str(pagina_alvo), exact=True).click(timeout=3000)
        print(f"   ✓ Clicou no botão {pagina_alvo}")
        time.sleep(3)
        return True
    except Exception as e1:
        print(f"   ⚠️ Botão {pagina_alvo} não disponível")
    
    # Estratégia 2: Procurar botão "Próxima" por texto
    try:
        # Procurar por → ou "Próxima"
        botoes = page.locator('a').filter(has_text='→').or_(page.locator('a').filter(has_text='>'))
        if botoes.count() > 0:
            botoes.first.click(timeout=5000)
            print(f"   ✓ Clicou em botão 'Próxima' (→)")
            time.sleep(3)
            return True
    except Exception as e2:
        print(f"   ⚠️ Botão '→' não encontrado: {e2}")
    
    # Estratégia 3: JavaScript direto
    try:
        sucesso = page.evaluate("""
            () => {
                // Procurar todos os links
                const links = Array.from(document.querySelectorAll('a'));
                
                // Procurar por "→", ">", ou "Próxima"
                const botaoProxima = links.find(link => {
                    const texto = link.textContent.trim();
                    return texto === '→' || texto === '>' || texto.toLowerCase().includes('próxima');
                });
                
                if (botaoProxima) {
                    botaoProxima.click();
                    return true;
                }
                
                return false;
            }
        """)
        
        if sucesso:
            print(f"   ✓ Clicou via JavaScript")
            time.sleep(3)
            return True
        else:
            print(f"   ⚠️ Botão não encontrado via JavaScript")
    except Exception as e3:
        print(f"   ⚠️ Erro JavaScript: {e3}")
    
    print(f"   ❌ FALHA: Não conseguiu navegar para página {pagina_alvo}")
    return False


def extrair_lista_materias(page):
    """
    Extrai lista de matérias com navegação robusta
    """
    print("\n" + "=" * 80)
    print("FASE 1: Extraindo matérias")
    print("=" * 80)
    
    materias = []
    
    # Navegar para página inicial
    print("\n📄 Navegando para página de matérias...")
    page.goto("https://www.tecconcursos.com.br/materias/")
    page.wait_for_load_state("domcontentloaded")
    time.sleep(3)
    
    # Descobrir total de matérias e calcular páginas
    info = page.evaluate("""
        () => {
            const texto = document.body.textContent;
            const match = texto.match(/Foram encontradas (\\d+) matérias/);
            const total_materias = match ? parseInt(match[1]) : 0;
            const materias_por_pagina = document.querySelectorAll('a.materia-item-link').length;
            
            return {
                total_materias: total_materias,
                materias_por_pagina: materias_por_pagina
            };
        }
    """)
    
    total_materias = info['total_materias']
    materias_por_pagina = info['materias_por_pagina'] or 10
    num_paginas = math.ceil(total_materias / materias_por_pagina) if total_materias > 0 else 1
    
    print(f"📊 Total de matérias: {total_materias}")
    print(f"📊 Matérias por página: {materias_por_pagina}")
    print(f"📊 Páginas calculadas: {num_paginas}")
    
    # Extrair de cada página
    for pagina in range(1, num_paginas + 1):
        print(f"\n📄 Página {pagina}/{num_paginas}...")
        
        # Se não é a primeira página, navegar
        if pagina > 1:
            sucesso = clicar_proxima_pagina(page, pagina)
            if not sucesso:
                print(f"   ⚠️ Pulando página {pagina}")
                continue
            
            # Aguardar carregamento
            page.wait_for_load_state("domcontentloaded")
            time.sleep(2)
        
        # Extrair matérias da página atual
        try:
            dados = page.evaluate("""
                () => {
                    const materias = [];
                    const links = document.querySelectorAll('a.materia-item-link');
                    
                    links.forEach(link => {
                        const href = link.getAttribute('href');
                        const nome = link.textContent.trim();
                        
                        if (href && nome) {
                            let container = link.closest('div, li, span');
                            let parent = container ? container.parentElement : null;
                            let textoCompleto = parent ? parent.textContent : '';
                            const numeros = textoCompleto.match(/\\d+/g) || [];
                            
                            materias.push({
                                nome: nome,
                                slug: href.replace('https://www.tecconcursos.com.br/materias/', '').replace('/materias/', ''),
                                url: href.startsWith('http') ? href : 'https://www.tecconcursos.com.br' + href,
                                questoes: numeros[0] || '0',
                                comentadas: numeros[1] || '0',
                                teoria: numeros[2] || '0'
                            });
                        }
                    });
                    
                    return materias;
                }
            """)
            
            # Adicionar apenas matérias novas
            materias_novas = 0
            for materia in dados:
                if not any(m['slug'] == materia['slug'] for m in materias):
                    materias.append(materia)
                    materias_novas += 1
            
            print(f"   ✓ {len(dados)} matérias na página | {materias_novas} novas | Total: {len(materias)}")
            
            # Debug: mostrar primeira matéria
            if dados:
                print(f"   📋 Primeira: {dados[0]['nome']}")
            
        except Exception as e:
            print(f"   ⚠️ Erro ao extrair: {e}")
    
    print(f"\n✅ Total de matérias únicas: {len(materias)}")
    
    # Verificar se pegou todas
    if len(materias) < total_materias:
        print(f"⚠️  ATENÇÃO: Esperado {total_materias}, extraído {len(materias)}")
        print(f"⚠️  Faltaram: {total_materias - len(materias)} matérias")
    
    return materias


def extrair_assuntos_materia(page, materia):
    """Extrai assuntos usando o seletor correto: a.subassunto-nome"""
    print(f"\n  🔍 {materia['nome']}")
    
    try:
        page.goto(materia['url'])
        page.wait_for_load_state("domcontentloaded")
        time.sleep(2)
        
        assuntos = page.evaluate("""
            () => {
                const assuntos = [];
                const links = document.querySelectorAll('a.subassunto-nome');
                
                links.forEach(link => {
                    const texto = link.textContent.trim();
                    const href = link.getAttribute('href');
                    
                    if (href && texto) {
                        let nivel = 0;
                        let elemento = link;
                        while (elemento && nivel < 10) {
                            if (elemento.tagName === 'UL' || elemento.tagName === 'OL') {
                                nivel++;
                            }
                            elemento = elemento.parentElement;
                        }
                        
                        let container = link.closest('div, li, tr');
                        let textoContainer = container ? container.textContent : '';
                        const numeros = textoContainer.match(/\\d+/g) || [];
                        
                        assuntos.push({
                            nome: texto,
                            url: href.startsWith('http') ? href : 'https://www.tecconcursos.com.br' + href,
                            nivel: nivel,
                            questoes: numeros[0] || '0',
                            comentadas: numeros[1] || '0',
                            teoria: numeros[2] || '0'
                        });
                    }
                });
                
                const assuntosUnicos = [];
                const nomesVistos = new Set();
                
                for (const assunto of assuntos) {
                    if (!nomesVistos.has(assunto.nome)) {
                        nomesVistos.add(assunto.nome);
                        assuntosUnicos.push(assunto);
                    }
                }
                
                return assuntosUnicos;
            }
        """)
        
        print(f"    ✓ {len(assuntos)} assuntos")
        return assuntos
        
    except Exception as e:
        print(f"    ⚠️ Erro: {e}")
        return []


def extrair_tudo(email=None, senha=None, limite_materias=None):
    """Função principal"""
    print("\n" + "=" * 80)
    print("🚀 EXTRAÇÃO TEC CONCURSOS")
    print("   VERSÃO ROBUSTA (143 MATÉRIAS)")
    print("=" * 80)
    print(f"⏰ Início: {datetime.now().strftime('%H:%M:%S')}")
    if limite_materias:
        print(f"⚠️  Modo teste: {limite_materias} matérias")
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=100)
        context = browser.new_context(viewport={'width': 1920, 'height': 1080})
        page = context.new_page()
        page.set_default_timeout(60000)  # 60 segundos
        
        # LOGIN
        if not fazer_login_manual(page, email, senha):
            browser.close()
            return []
        
        # FASE 1: Matérias
        materias = extrair_lista_materias(page)
        
        if not materias:
            print("\n❌ Nenhuma matéria!")
            browser.close()
            return []
        
        if limite_materias:
            materias = materias[:limite_materias]
        
        # FASE 2: Assuntos
        print("\n" + "=" * 80)
        print(f"FASE 2: Extraindo assuntos ({len(materias)} matérias)")
        print("=" * 80)
        
        for i, materia in enumerate(materias, 1):
            print(f"\n[{i}/{len(materias)}] {materia['nome']}")
            
            assuntos = extrair_assuntos_materia(page, materia)
            materia['assuntos'] = assuntos
            materia['total_assuntos'] = len(assuntos)
            
            if i % 10 == 0:
                salvar_progresso(materias, i)
        
        # FASE 3: Salvar
        print("\n" + "=" * 80)
        print("FASE 3: Salvando")
        print("=" * 80)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        filename_json = f'materias_assuntos_COMPLETO_{timestamp}.json'
        with open(filename_json, 'w', encoding='utf-8') as f:
            json.dump(materias, f, ensure_ascii=False, indent=2)
        print(f"\n✅ JSON: {filename_json}")
        
        filename_txt = f'materias_assuntos_COMPLETO_{timestamp}.txt'
        salvar_resumo_texto(materias, filename_txt)
        print(f"✅ TXT: {filename_txt}")
        
        # Estatísticas
        print("\n" + "=" * 80)
        print("📊 ESTATÍSTICAS")
        print("=" * 80)
        print(f"Matérias: {len(materias)}")
        
        total_assuntos = sum(m['total_assuntos'] for m in materias)
        print(f"Assuntos: {total_assuntos}")
        
        media = total_assuntos / len(materias) if materias else 0
        print(f"Média: {media:.1f} assuntos/matéria")
        
        print("\n🏆 Top 10:")
        top10 = sorted(materias, key=lambda m: m['total_assuntos'], reverse=True)[:10]
        for i, m in enumerate(top10, 1):
            print(f"  {i}. {m['nome']}: {m['total_assuntos']} assuntos")
        
        print(f"\n⏰ Fim: {datetime.now().strftime('%H:%M:%S')}")
        print("=" * 80)
        
        browser.close()
        return materias


def salvar_progresso(materias, indice):
    """Salva progresso"""
    filename = f'progresso_{indice}.json'
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(materias, f, ensure_ascii=False, indent=2)
    print(f"    💾 Progresso: {filename}")


def salvar_resumo_texto(materias, filename):
    """Salva resumo legível"""
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("MATÉRIAS E ASSUNTOS - TEC CONCURSOS\n")
        f.write("=" * 80 + "\n\n")
        f.write(f"Data: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
        f.write(f"Matérias: {len(materias)}\n")
        f.write(f"Assuntos: {sum(m['total_assuntos'] for m in materias)}\n\n")
        
        for i, materia in enumerate(materias, 1):
            f.write("-" * 80 + "\n")
            f.write(f"{i}. {materia['nome']}\n")
            f.write(f"   Questões: {materia['questoes']} | Comentadas: {materia['comentadas']} | Teoria: {materia['teoria']}\n")
            f.write(f"   URL: {materia['url']}\n")
            f.write(f"   Assuntos: {materia['total_assuntos']}\n\n")
            
            if materia['assuntos']:
                f.write("   Lista:\n")
                for j, assunto in enumerate(materia['assuntos'], 1):
                    indent = "      " + ("  " * assunto.get('nivel', 0))
                    f.write(f"{indent}{j}. {assunto['nome']}")
                    if assunto.get('questoes', '0') != '0':
                        f.write(f" ({assunto['questoes']} questões)")
                    f.write("\n")
            else:
                f.write("   (Nenhum assunto)\n")
            
            f.write("\n")


if __name__ == "__main__":
    import sys
    
    EMAIL = "marroni.felipe@gmail.com"
    SENHA = "527412"
    LIMITE = None
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--test':
            LIMITE = 5
            print("⚠️  MODO TESTE: 5 matérias")
        elif sys.argv[1] == '--full':
            LIMITE = None
            print("🚀 MODO COMPLETO: Todas as 143 matérias")
    
    resultado = extrair_tudo(
        email=EMAIL,
        senha=SENHA,
        limite_materias=LIMITE
    )
    
    if resultado:
        print("\n✅ Extração concluída!")
        print(f"📁 Arquivos em: {Path.cwd()}")
    else:
        print("\n❌ Extração falhou.")
